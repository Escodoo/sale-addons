# Copyright 2026 - TODAY, Cristiano Mafra Junior <cristiano.mafra@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError
from odoo.tests import TransactionCase
from odoo.tests.common import tagged


@tagged("post_install", "-at_install")
class TestSaleOrderSeValidation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.company = cls.env.ref("l10n_br_base.empresa_lucro_presumido")
        cls.env.user.company_ids |= cls.company
        cls.env.user.company_id = cls.company
        cls.partner = cls.env.ref("l10n_br_base.res_partner_cliente1_sp")
        cls.product = cls.env.ref("product.product_product_27")
        cls.fiscal_operation = cls.env.ref("l10n_br_fiscal.fo_venda")
        cls.se_operation_line = cls.env.ref("l10n_br_fiscal.fo_venda_servico")
        cls.other_operation_line = cls.env.ref("l10n_br_fiscal.fo_venda_venda")
        cls.irpj_wh_tax = cls.env["l10n_br_fiscal.tax"].search(
            [("tax_domain", "=", "irpj_wh")], limit=1
        )

    def _create_order(self, line_vals_list):
        return self.env["sale.order"].create(
            {
                "company_id": self.company.id,
                "partner_id": self.partner.id,
                "fiscal_operation_id": self.fiscal_operation.id,
                "order_line": [(0, 0, vals) for vals in line_vals_list],
            }
        )

    def _base_line_vals(self, operation_line, irpj_wh_tax=False):
        return {
            "product_id": self.product.id,
            "product_uom_qty": 1.0,
            "price_unit": 100.0,
            "fiscal_operation_id": self.fiscal_operation.id,
            "fiscal_operation_line_id": operation_line.id,
            "irpj_wh_tax_id": irpj_wh_tax.id if irpj_wh_tax else False,
        }

    def test_se_lines_consistent_do_not_block_confirmation(self):
        order = self._create_order(
            [
                self._base_line_vals(self.se_operation_line, self.irpj_wh_tax),
                self._base_line_vals(self.se_operation_line, self.irpj_wh_tax),
            ]
        )
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_se_lines_mismatch_blocks_confirmation(self):
        order = self._create_order(
            [
                self._base_line_vals(self.se_operation_line, self.irpj_wh_tax),
                self._base_line_vals(self.se_operation_line, False),
            ]
        )
        with self.assertRaises(UserError):
            order.action_confirm()

    def test_non_se_lines_mismatch_is_not_validated(self):
        order = self._create_order(
            [
                self._base_line_vals(self.other_operation_line, self.irpj_wh_tax),
                self._base_line_vals(self.other_operation_line, False),
            ]
        )
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_se_lines_mismatch_is_not_validated_when_disabled_on_company(self):
        self.company.enforce_se_fiscal_lines_consistency = False
        order = self._create_order(
            [
                self._base_line_vals(self.se_operation_line, self.irpj_wh_tax),
                self._base_line_vals(self.se_operation_line, False),
            ]
        )
        order.action_confirm()
        self.assertEqual(order.state, "sale")
