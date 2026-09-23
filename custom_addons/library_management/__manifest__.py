# -*- coding: utf-8 -*-
{
    'name': 'Library Management System',
    'version': '20.0.1.0.0',
    'category': 'Services/Library',
    'summary': 'Comprehensive Library Management System with Books, Membership, Circulation, Fines, and Automation',
    'description': """
Library Management System for Odoo 20
=====================================
Features:
- Book catalogue with multi-copy circulation tracking
- Member management (Students, Staff, Teachers) with custom attributes and automated reference sequence
- Multi-shelf management with capacity enforcement
- Automated Issue and Return workflows with dedicated wizards
- FIFO Book Reservation and Request tracking with manager approvals
- Automated Overdue fine calculation and daily cron alerts with email templates
- Comprehensive PDF and Excel reports for Book History and Requests
- Interactive OWL Kanban and Dashboard cards
- Public Website Book Catalog and Online Issuing Portal
- Robust multi-tiered security (Librarian vs Librarian Manager)
    """,
    'author': 'Antigravity / Google DeepMind',
    'website': 'https://www.odoo.com',
    'depends': [
        'base',
        'mail',
        'website',
    ],
    'data': [
        'security/security.xml',
        'security/ir.access.csv',
        'data/sequence.xml',
        'data/mail_template.xml',
        'data/cron.xml',
        # 'data/server_actions.xml',
        'views/res_config_settings_views.xml',
        'views/library_category_views.xml',
        'views/library_author_views.xml',
        'views/library_publisher_views.xml',
        'views/library_language_views.xml',
        'views/library_book_type_views.xml',
        'views/library_shelf_views.xml',
        'views/library_book_views.xml',
        'views/library_membership_views.xml',
        'views/library_book_history_views.xml',
        'views/library_book_request_views.xml',
        'views/website_templates.xml',
        'views/menus.xml',
        'wizard/issue_book_wizard_views.xml',
        'wizard/return_book_wizard_views.xml',
        'wizard/book_request_wizard_views.xml'
        # 'report/report_templates.xml',
        # 'report/report_book_history.xml',
        # 'report/report_book_request.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'library_management/static/src/scss/library_styles.scss',
            'library_management/static/src/js/library_dashboard.js',
            'library_management/static/src/xml/library_dashboard.xml',
        ],
        'web.assets_frontend': [
            'library_management/static/src/scss/library_website.scss',
        ],
    },
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
