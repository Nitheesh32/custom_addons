# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryPublisher(models.Model):
    _name = 'library.publisher'
    _description = 'Library Publisher'
    _order = 'name'

    name = fields.Char(string='Publisher Name', required=True, help='Name of the publishing company')
    book_ids = fields.One2many('library.book', 'publisher_id', string='Books')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Publisher name must be unique!')
    ]

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            if not rec.name or not rec.name.strip():
                raise ValidationError(_("Publisher Name cannot be empty or whitespace."))
