# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryBookCategory(models.Model):
    _name = 'library.book.category'
    _description = 'Library Book Category'
    _order = 'name'

    name = fields.Char(string='Category Name', required=True, help='Name of the book category (e.g. Computer Science, Literature, Science)')
    book_ids = fields.One2many('library.book', 'category_id', string='Books')
    shelf_ids = fields.One2many('library.shelf', 'category_id', string='Shelves')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Category name must be unique!')
    ]

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            if not rec.name or not rec.name.strip():
                raise ValidationError(_("Category Name cannot be empty or whitespace."))
