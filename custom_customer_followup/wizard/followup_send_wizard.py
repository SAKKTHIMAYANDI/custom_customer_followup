from odoo import _, api, fields, models


class FollowupSendWizard(models.TransientModel):
    _name = 'followup.send.wizard'
    _description = 'Send Customer Follow-ups'

    partner_ids = fields.Many2many(
        'res.partner', string='Customers',
        default=lambda self: self._default_partner_ids(),
    )
    level_id = fields.Many2one(
        'followup.level', string='Force Level',
        help='Leave empty to use the level each customer has reached.',
    )
    send_email = fields.Boolean(string='Send Emails', default=True)
    print_report = fields.Boolean(string='Also Print Consolidated Report')

    @api.model
    def _default_partner_ids(self):
        ids = self.env.context.get('active_ids') or []
        if self.env.context.get('active_model') == 'res.partner' and ids:
            return [(6, 0, ids)]
        partners = self.env['res.partner'].search([
            ('customer_rank', '>', 0),
            ('parent_id', '=', False),
        ]).filtered(lambda p: p.followup_status == 'in_need')
        return [(6, 0, partners.ids)]

    def action_send(self):
        self.ensure_one()
        sent = self.env['res.partner']
        if self.send_email:
            sent = self.partner_ids._send_followup(
                level=self.level_id or None, force=bool(self.level_id))
        if self.print_report:
            return self.env.ref(
                'custom_customer_followup.action_report_followup_all'
            ).report_action(self.partner_ids)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Follow-up'),
                'message': _('%s reminder(s) sent.', len(sent)),
                'type': 'success',
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
