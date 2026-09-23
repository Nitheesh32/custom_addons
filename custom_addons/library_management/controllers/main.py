# -*- coding: utf-8 -*-
import io
from odoo import http, fields, _
from odoo.http import request

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None

class LibraryWebsiteController(http.Controller):

    @http.route(['/library/books', '/library/books/page/<int:page>'], type='http', auth='public', website=True)
    def library_books(self, search='', category_id=None, **kwargs):
        domain = [('status', '=', 'available')]
        
        if search:
            domain += ['|', '|', ('name', 'ilike', search), ('isbn', 'ilike', search), ('author_id.name', 'ilike', search)]
        
        if category_id:
            try:
                cat_id = int(category_id)
                domain.append(('category_id', '=', cat_id))
            except (ValueError, TypeError):
                pass

        books = request.env['library.book'].sudo().search(domain)
        categories = request.env['library.book.category'].sudo().search([])

        values = {
            'books': books,
            'categories': categories,
            'search': search,
            'current_category': int(category_id) if category_id else None,
        }
        return request.render('library_management.website_library_books', values)

    @http.route(['/library/book/<model("library.book"):book>'], type='http', auth='public', website=True)
    def library_book_detail(self, book, **kwargs):
        values = {
            'book': book.sudo(),
        }
        return request.render('library_management.website_library_book_detail', values)

    @http.route('/library/book/submit_request', type='http', auth='public', website=True, methods=['POST'], csrf=True)
    def library_book_submit_request(self, book_id, member_reference, **kwargs):
        book = request.env['library.book'].sudo().browse(int(book_id))
        member = request.env['library.membership'].sudo().search([
            '|', ('reference_number', '=', member_reference.strip()),
            ('email', '=', member_reference.strip())
        ], limit=1)

        if not member:
            return request.render('library_management.website_request_result', {
                'error': _('No registered member found with Reference or Email: %s') % member_reference,
                'book': book
            })

        # Check existing request
        existing = request.env['library.book.request'].sudo().search([
            ('member_id', '=', member.id),
            ('book_id', '=', book.id),
            ('status', 'in', ['requested', 'approved', 'reserved'])
        ], limit=1)

        if existing:
            return request.render('library_management.website_request_result', {
                'warning': _('You already have an active request/reservation for this book (%s).') % book.name,
                'book': book,
                'member': member
            })

        # Create new request
        new_request = request.env['library.book.request'].sudo().create({
            'member_id': member.id,
            'book_id': book.id,
            'requested_date': fields.Date.today(),
            'status': 'requested',
        })

        return request.render('library_management.website_request_result', {
            'success': True,
            'request': new_request,
            'book': book,
            'member': member
        })

    # ==========================
    # Excel Report Controllers
    # ==========================
    @http.route('/library/report/book_history_excel', type='http', auth='user')
    def export_book_history_excel(self, **kwargs):
        if not xlsxwriter:
            return request.not_found()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Circulation History')

        # Formats
        header_format = workbook.add_format({
            'bold': True, 'bg_color': '#4A90E2', 'font_color': '#FFFFFF',
            'border': 1, 'align': 'center', 'valign': 'vcenter'
        })
        cell_format = workbook.add_format({'border': 1, 'valign': 'vcenter'})
        date_format = workbook.add_format({'border': 1, 'num_format': 'yyyy-mm-dd', 'align': 'center'})
        num_format = workbook.add_format({'border': 1, 'num_format': '#,##0.00', 'align': 'right'})

        headers = [
            'Record ID', 'Book Title', 'ISBN', 'Member Name', 'Member Reference',
            'Member Type', 'Issue Date', 'Due Date', 'Return Date', 'Status',
            'Late Days', 'Fine Amount'
        ]

        worksheet.set_row(0, 25)
        for col_idx, header in enumerate(headers):
            worksheet.write(0, col_idx, header, header_format)
            worksheet.set_column(col_idx, col_idx, 18)

        records = request.env['library.book.history'].search([])
        row = 1
        for rec in records:
            worksheet.write(row, 0, rec.id, cell_format)
            worksheet.write(row, 1, rec.book_id.name or '', cell_format)
            worksheet.write(row, 2, rec.book_id.isbn or '', cell_format)
            worksheet.write(row, 3, rec.member_id.name or '', cell_format)
            worksheet.write(row, 4, rec.member_id.reference_number or '', cell_format)
            worksheet.write(row, 5, rec.member_type or '', cell_format)
            worksheet.write_datetime(row, 6, rec.issued_date, date_format) if rec.issued_date else worksheet.write(row, 6, '', cell_format)
            worksheet.write_datetime(row, 7, rec.due_date, date_format) if rec.due_date else worksheet.write(row, 7, '', cell_format)
            worksheet.write_datetime(row, 8, rec.returned_date, date_format) if rec.returned_date else worksheet.write(row, 8, '', cell_format)
            worksheet.write(row, 9, dict(rec._fields['status'].selection).get(rec.status, rec.status), cell_format)
            worksheet.write(row, 10, rec.late_days, cell_format)
            worksheet.write(row, 11, rec.fine_amount, num_format)
            row += 1

        workbook.close()
        output.seek(0)
        
        filename = f"Library_Circulation_History_{fields.Date.today()}.xlsx"
        return request.make_response(
            output.getvalue(),
            headers=[
                ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                ('Content-Disposition', content_disposition(filename))
            ]
        )

    @http.route('/library/report/book_request_excel', type='http', auth='user')
    def export_book_request_excel(self, **kwargs):
        if not xlsxwriter:
            return request.not_found()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Book Requests')

        header_format = workbook.add_format({
            'bold': True, 'bg_color': '#50E3C2', 'font_color': '#1A1A1A',
            'border': 1, 'align': 'center', 'valign': 'vcenter'
        })
        cell_format = workbook.add_format({'border': 1, 'valign': 'vcenter'})
        date_format = workbook.add_format({'border': 1, 'num_format': 'yyyy-mm-dd', 'align': 'center'})

        headers = [
            'Request ID', 'Book Title', 'ISBN', 'Member Name',
            'Member Reference', 'Member Type', 'Requested Date', 'Status'
        ]

        worksheet.set_row(0, 25)
        for col_idx, header in enumerate(headers):
            worksheet.write(0, col_idx, header, header_format)
            worksheet.set_column(col_idx, col_idx, 20)

        records = request.env['library.book.request'].search([])
        row = 1
        for rec in records:
            worksheet.write(row, 0, rec.id, cell_format)
            worksheet.write(row, 1, rec.book_id.name or '', cell_format)
            worksheet.write(row, 2, rec.book_id.isbn or '', cell_format)
            worksheet.write(row, 3, rec.member_id.name or '', cell_format)
            worksheet.write(row, 4, rec.member_id.reference_number or '', cell_format)
            worksheet.write(row, 5, rec.member_type or '', cell_format)
            worksheet.write_datetime(row, 6, rec.requested_date, date_format) if rec.requested_date else worksheet.write(row, 6, '', cell_format)
            worksheet.write(row, 7, dict(rec._fields['status'].selection).get(rec.status, rec.status), cell_format)
            row += 1

        workbook.close()
        output.seek(0)

        filename = f"Library_Book_Requests_{fields.Date.today()}.xlsx"
        return request.make_response(
            output.getvalue(),
            headers=[
                ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                ('Content-Disposition', content_disposition(filename))
            ]
        )
