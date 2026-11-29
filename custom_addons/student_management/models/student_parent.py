# -*- coding: utf-8 -*-

from odoo import fields, models


class StudentParent(models.Model):
    _name = 'student.parent'
    _description = 'Student Parent'
    _order = 'name'

    name = fields.Char(
        string='Parent Name',
        required=True,
        help='Full name of the parent or guardian',
    )
    relationship = fields.Selection(
        [
            ('father', 'Father'),
            ('mother', 'Mother'),
            ('guardian', 'Guardian'),
        ],
        string='Relationship',
        required=True,
        help='Relationship to the student',
    )
    date_of_birth = fields.Date(
        string='Date of Birth',
        help='Parent or guardian date of birth',
    )
    email = fields.Char(
        string='Email',
        help='Parent or guardian email address',
    )
    phone = fields.Char(
        string='Phone',
        help='Parent or guardian phone number',
    )
    address = fields.Text(
        string='Address',
        help='Parent or guardian home address',
    )
    student_ids = fields.One2many(
        'student.student',
        'parent_id',
        string='Students',
    )
