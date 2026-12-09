from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    followup_level_id = fields.Many2one(
        'followup.level', string='Current Follow-up Level', copy=False,
        company_dependent=True,
    )
    followup_last_date = fields.Date(
        string='Last Reminder Date', copy=False, company_dependent=True,
    )
    followup_next_date = fields.Date(
        string='Next Reminder Date', compute='_compute_followup_status',
    )
    followup_status = fields.Selection(
        [('no_action', 'No Action Needed'),
         ('in_need', 'In Need of Action'),
         ('with_overdue', 'With Overdue Invoices')],
        string='Follow-up Status', compute='_compute_followup_status',
    )
    followup_blocked = fields.Boolean(
        string='Exclude from Follow-up', copy=False, company_dependent=True,
    )
    overdue_amount = fields.Monetary(
        string='Overdue Amount', compute='_compute_followup_status',
        currency_field='followup_currency_id',
    )
    followup_currency_id = fields.Many2one(
        'res.currency', compute='_compute_followup_currency',
    )

    def _compute_followup_currency(self):
        for partner in self:
            partner.followup_currency_id = self.env.company.currency_id

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _get_overdue_invoices(self, company=None):
        """Posted, unpaid customer invoices past their due date."""
        self.ensure_one()
        company = company or self.env.company
        return self.env['account.move'].search([
            ('partner_id', 'child_of', self.commercial_partner_id.id),
            ('move_type', '=', 'out_invoice'),
            ('state', '=', 'posted'),
            ('payment_state', 'in', ('not_paid', 'partial')),
            ('invoice_date_due', '<', fields.Date.context_today(self)),
            ('company_id', '=', company.id),
        ], order='invoice_date_due')

    def _get_followup_level_for(self, invoices, company=None):
        """Return the highest level reached by the oldest overdue invoice."""
        company = company or self.env.company
        if not invoices:
            return self.env['followup.level']
        today = fields.Date.context_today(self)
        oldest_due = min(invoices.mapped('invoice_date_due'))
        days_late = (today - oldest_due).days
        levels = self.env['followup.level'].search(
            [('company_id', '=', company.id), ('delay', '<=', days_late)],
            order='delay desc', limit=1,
        )
        return levels

    @api.depends_context('company')
    def _compute_followup_status(self):
        today = fields.Date.context_today(self)
        for partner in self:
            invoices = partner._get_overdue_invoices()
            partner.overdue_amount = sum(invoices.mapped('amount_residual'))
            level = partner._get_followup_level_for(invoices)
            if not invoices:
                partner.followup_status = 'no_action'
                partner.followup_next_date = False
            elif level and level != partner.followup_level_id:
                partner.followup_status = 'in_need'
                partner.followup_next_date = today
            else:
                partner.followup_status = 'with_overdue'
                next_level = self.env['followup.level'].search([
                    ('company_id', '=', self.env.company.id),
                    ('delay', '>', level.delay if level else -1),
                ], order='delay', limit=1)
                oldest_due = min(invoices.mapped('invoice_date_due'))
                partner.followup_next_date = (
                    oldest_due + timedelta(days=next_level.delay)
                    if next_level else False
                )

    # ------------------------------------------------------------------
    # Sending
    # ------------------------------------------------------------------
    def _send_followup(self, level=None, force=False):
        """Send the reminder for each partner. Returns partners that were emailed."""
        sent = self.env['res.partner']
        for partner in self:
            if partner.followup_blocked and not force:
                continue
            # No email address: skip, so nothing is sent and the level is
            # not marked as done (the reminder is retried once an email is added).
            if not (partner.email or '').strip():
                continue
            invoices = partner._get_overdue_invoices()
            if not invoices:
                continue
            partner_level = level or partner._get_followup_level_for(invoices)
            if not partner_level:
                continue
            if (not force and partner.followup_level_id == partner_level):
                continue
            # Save the level first so the email template renders this
            # level's message, not the previous one.
            partner.write({
                'followup_level_id': partner_level.id,
                'followup_last_date': fields.Date.context_today(partner),
            })
            if partner_level.send_email and partner_level.mail_template_id:
                # No email layout: removes the "Your Contact / name" header
                # and the "Powered by Odoo" footer. The mail is still linked
                # to the customer, so it shows in the chatter.
                partner_level.mail_template_id.with_context(
                    followup_level=partner_level,
                ).send_mail(
                    partner.id, force_send=True, email_layout_xmlid=False,
                )
                sent |= partner
        return sent

    @api.model
    def _cron_send_followups(self):
        for company in self.env['res.company'].search([]):
            partners = self.with_company(company).search([
                ('customer_rank', '>', 0),
                ('parent_id', '=', False),
            ])
            partners.with_company(company)._send_followup()

    def action_send_followup(self):
        # Check the email address first, then send.
        missing = self.filtered(lambda p: not (p.email or '').strip())
        print(f"Missing email addresses for partners: {missing.mapped('display_name')}")
        if missing:
            raise UserError(_(
                "No email address found for: %s.\n\n"
                "Please add an email address on the customer form, save it, "
                "and click Send Reminder again.",
                ', '.join(missing.mapped('display_name')),
            ))
        sent = self._send_followup(force=True)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Follow-up'),
                'message': _('%s reminder(s) sent.', len(sent)),
                'type': 'success',
                'sticky': False,
            },
        }

    def action_print_followup(self):
        return self.env.ref(
            'custom_customer_followup.action_report_followup'
        ).report_action(self)

    def action_open_overdue_invoices(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Overdue Invoices'),
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self._get_overdue_invoices().ids)],
        }
