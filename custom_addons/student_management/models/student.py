# -*- coding: utf-8 -*-

from odoo import fields, models


class Student(models.Model):
    _name = 'student.student'
    _description = 'Student'
    _order = 'name, admission_no'

    name = fields.Char(
        string='Student Name',
        required=True,
        help='Full name of the student',
    )
    admission_no = fields.Char(
        string='Admission Number',
        required=True,
        help='Unique admission number assigned to the student',
    )
    email = fields.Char(
        string='Email',
        help='Student email address',
    )
    phone = fields.Char(
        string='Phone',
        help='Student phone number',
    )
    parent_id = fields.Many2one(
        'student.parent',
        string='Parent',
        ondelete='set null',
        help='Parent or guardian responsible for the student',
    )
    date_of_birth = fields.Date(
        string='Date of Birth',
        help='Student date of birth',
    )
    gender = fields.Selection(
        [
            ('male', 'Male'),
            ('female', 'Female'),
            ('other', 'Other'),
        ],
        string='Gender',
        help='Student gender',
    )
    class_name = fields.Char(
        string='Class',
        help='Current class or grade',
    )
    active = fields.Boolean(
        string='Active',
        default=True,
        help='Set false to archive the student',
    )

    _admission_no_unique = models.UniqueIndex(
        '(admission_no)',
        'Admission Number must be unique.',
    )
