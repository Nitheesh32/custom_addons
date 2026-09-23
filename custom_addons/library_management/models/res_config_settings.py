# -*- coding: utf-8 -*-
from odoo import models, fields, api

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    fine_per_day = fields.Float(
        string='Late Fine Rate per Day',
        config_parameter='library_management.fine_per_day',
        default=5.0,
        help='Default late fine charged per day after due date'
    )
    borrow_duration_days = fields.Integer(
        string='Default Borrowing Duration (Days)',
        config_parameter='library_management.borrow_duration_days',
        default=14,
        help='Standard number of days a member is allowed to borrow a book'
    )
