# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LibraryBook(models.Model):
    _name = 'library.book'
    _description = 'Library Book'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(string='Book Title', required=True, tracking=True, help='Title of the book')
    photo = fields.Binary(string='Book Cover', attachment=True, help='Cover image of the book')
    isbn = fields.Char(string='ISBN', tracking=True, help='International Standard Book Number (ISBN-10 or ISBN-13)')
    publish_date = fields.Date(string='Publish Date', help='Date when the book was published')
    author_id = fields.Many2one('library.author', string='Author', tracking=True, help='Author of the book')
    shelf_ids = fields.Many2many(
        'library.shelf',
        'library_book_shelf_rel',
        'book_id',
        'shelf_id',
        string='Shelves',
        help='Shelves where copies of this book are located'
    )
    color = fields.Integer(string='Color Index')
    category_id = fields.Many2one('library.book.category', string='Category', tracking=True, help='Book category')
    book_type_id = fields.Many2one('library.book.type', string='Book Type', tracking=True, help='Format/Type of book')
    publisher_id = fields.Many2one('library.publisher', string='Publisher', tracking=True, help='Publisher company')
    language_id = fields.Many2one('library.language', string='Language', help='Language of the book')
    
    total_copies = fields.Integer(string='Total Copies', default=1, required=True, tracking=True, help='Total physical copies owned by the library')
    issued_copies = fields.Integer(string='Issued Copies', compute='_compute_copies', store=True, help='Currently issued active copies')
    reserved_copies = fields.Integer(string='Reserved Copies', compute='_compute_copies', store=True, help='Currently reserved copies awaiting pickup')
    available_copies = fields.Integer(string='Available Copies', compute='_compute_copies', store=True, help='Calculated physical copies ready for circulation')
    
    book_history_ids = fields.One2many('library.book.history', 'book_id', string='Circulation History')
    book_request_ids = fields.One2many('library.book.request', 'book_id', string='Book Requests')
    
    status = fields.Selection([
        ('available', 'Available'),
        ('not_available', 'Not Available')
    ], string='Availability Status', compute='_compute_status', store=True, tracking=True)

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True
    )
    price = fields.Monetary(string='Price', currency_field='currency_id', help='Purchase price or replacement value of the book')
    description = fields.Text(string='Description / Summary', help='Brief synopsis or summary of the book')
    shelf_count = fields.Integer(string='Shelf Count', compute='_compute_shelf_count')

    _sql_constraints = [
        ('isbn_uniq', 'unique(isbn)', 'ISBN must be unique across all books!')
    ]

    @api.depends('shelf_ids')
    def _compute_shelf_count(self):
        for rec in self:
            rec.shelf_count = len(rec.shelf_ids)

    @api.depends('total_copies', 'book_history_ids.status', 'book_request_ids.status')
    def _compute_copies(self):
        for book in self:
            active_issues = book.book_history_ids.filtered(lambda h: h.status == 'issued')
            active_reservations = book.book_request_ids.filtered(lambda r: r.status == 'reserved')
            book.issued_copies = len(active_issues)
            book.reserved_copies = len(active_reservations)
            book.available_copies = max(0, book.total_copies - book.issued_copies - book.reserved_copies)

    @api.depends('available_copies')
    def _compute_status(self):
        for book in self:
            book.status = 'available' if book.available_copies > 0 else 'not_available'

    @api.constrains('total_copies')
    def _check_total_copies(self):
        for book in self:
            if book.total_copies < 0:
                raise ValidationError(_("Total copies cannot be negative."))
            if book.total_copies < (book.issued_copies + book.reserved_copies):
                raise ValidationError(
                    _("Total copies cannot be less than currently circulating copies (%s issued, %s reserved).")
                    % (book.issued_copies, book.reserved_copies)
                )

    @api.constrains('price')
    def _check_price(self):
        for book in self:
            if book.price < 0:
                raise ValidationError(_("Book price cannot be negative."))

    def action_view_shelves(self):
        self.ensure_one()
        return {
            'name': _('Shelves for %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'library.shelf',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.shelf_ids.ids)],
        }

    def _check_and_reserve_next_request(self):
        """Auto-reserves the first approved request in FIFO queue if available copies exist."""
        for book in self:
            if book.available_copies > 0:
                waiting_requests = self.env['library.book.request'].search([
                    ('book_id', '=', book.id),
                    ('status', 'in', ['approved', 'requested'])
                ], order='requested_date asc, id asc', limit=book.available_copies)
                for req in waiting_requests:
                    req.write({'status': 'reserved'})
