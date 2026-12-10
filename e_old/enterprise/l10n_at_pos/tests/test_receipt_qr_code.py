from odoo.tests import TransactionCase, tagged
from odoo.tools.image import base64_to_image


@tagged('post_install', '-at_install', 'post_install_l10n')
class TestReceiptQrCode(TransactionCase):

    def test_receipt_qr_code_is_not_oversized(self):
        """ The QR code is printed about 256px wide: a much bigger image is
        not drawn on the first print on iOS. It keeps its white quiet zone so
        that it does not touch what is printed next to it. """
        qr_data = '_'.join([
            '', 'R1-AT1', '00000000-0000-0000-0000-000000000000', '1', '2026-01-01T12:00:00',
            '0,00', '10,00', '0,00', '0,00', '0,00', 'AAAAAAAAAAA=', '0000000000000000', 'AAAAAAAAAAA=',
            'A' * 86,
        ])
        qr_image = self.env['pos.order']._generate_qr_code_image(qr_data)
        image = base64_to_image(qr_image).convert('L')
        self.assertEqual(image.width, image.height)
        self.assertLessEqual(image.width, 300)
        self.assertEqual(image.getpixel((0, 0)), 255)
