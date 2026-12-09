{
    'name': 'Customer Follow-up (Community & Enterprise)',
    'version': '19.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': 'Automatic and manual payment reminders for overdue customer invoices',
    'description': """
Customer Follow-up
==================
* Configurable follow-up levels (days after due date, email template, print letter)
* Automatic daily reminders through a scheduled action
* Manual single or batch sending through a wizard
* Overdue invoice table inside the email
* PDF overdue letter
* Messages logged in the customer chatter
* Works on Odoo Community and Enterprise (depends only on account and mail)
    """,
    'author': 'USA Software Technologies',
    'website': 'https://usa-software-technologies.odoo.com/',
    'support': 'usasoftwaretechnologies@gmail.com',
    'license': 'LGPL-3',
    'depends': ['account', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/mail_template_data.xml',
        'data/followup_level_data.xml',
        'data/ir_cron_data.xml',
        'views/followup_level_views.xml',
        'views/res_partner_views.xml',
        'wizard/followup_send_wizard_views.xml',
        'report/followup_report.xml',
        'report/followup_report_template.xml',
        'views/menus.xml',
    ],
   'images': [
        "static/description/banner.png"
    ],
    "price": 18.0,
    "currency": "USD",
    'installable': True,
    'application': False,
}
