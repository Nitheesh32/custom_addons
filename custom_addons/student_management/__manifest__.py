# -*- coding: utf-8 -*-

{
    'name': 'Student Management',
    'version': '20.0.1.0.0',
    'category': 'Education',
    'summary': 'Create and manage student records',
    'depends': ['base'],
    'data': [
        'security/ir.access.csv',
        'views/student_views.xml',
        'views/parent_views.xml',
    ],
    'application': True,
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
