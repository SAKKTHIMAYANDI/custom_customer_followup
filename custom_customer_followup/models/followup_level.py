from odoo import api, fields, models


class FollowupLevel(models.Model):
    _name = 'followup.level'
    _description = 'Customer Follow-up Level'
    _order = 'delay, id'

    name = fields.Char(string='Level Name', required=True, translate=True)
    delay = fields.Integer(
        string='Days After Due Date',
        required=True,
        default=7,
        help='Number of days after the invoice due date before this level applies.',
    )
    company_id = fields.Many2one(
        'res.company', string='Company', required=True,
        default=lambda self: self.env.company,
    )
    send_email = fields.Boolean(string='Send Email', default=True)
    print_letter = fields.Boolean(string='Print Letter', default=False)
    mail_template_id = fields.Many2one(
        'mail.template',
        string='Email Template',
        domain=[('model', '=', 'res.partner')],
    )
    description = fields.Text(
        string='Message',
        translate=True,
        help='Text shown at the top of the email and the letter.',
    )
    active = fields.Boolean(default=True)

    # Odoo 19: `_sql_constraints` is replaced by models.Constraint
    _delay_company_uniq = models.Constraint(
        'unique(delay, company_id)',
        'Two follow-up levels of the same company cannot share the same delay.',
    )

    @api.depends('name', 'delay')
    def _compute_display_name(self):
        for level in self:
            level.display_name = '%s (+%s d)' % (level.name, level.delay)
