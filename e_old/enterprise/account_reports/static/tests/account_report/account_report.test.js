import { expect, test } from "@odoo/hoot";

import {
    click,
    contains,
    mailModels,
} from  "@mail/../tests/mail_test_helpers";

import {
    defineModels,
    getService,
    mountWithCleanup,
    onRpc,
    patchWithCleanup,
} from "@web/../tests/web_test_helpers";
import { WebClient } from "@web/webclient/webclient";
import { download } from "@web/core/network/download";
import { animationFrame, queryAll } from "@odoo/hoot-dom";
import { Deferred } from "@odoo/hoot-mock";
// Due to dependency with mail module, we have to define their models for our tests.
defineModels(mailModels);

const getOptionMockResponse = {
    "companies": [],
    "variants_source_id": 14,
    "has_inactive_variants": false,
    "available_variants": [],
    "selected_variant_id": 14,
    "sections_source_id": 14,
    "sections": [],
    "has_inactive_sections": false,
    "report_id": 14,
    "date": {
        "string": "2025",
        "period_type": "fiscalyear",
        "mode": "range",
        "date_from": "2025-01-01",
        "date_to": "2025-12-31",
        "filter": "this_year"
    },
    "available_horizontal_groups": [],
    "selected_horizontal_group_id": null,
    "account_type": [],
    "all_entries": false,
    "aml_ir_filters": [],
    "buttons": [],
    "export_mode": null,
    "hide_0_lines": false,
    "multi_currency": false,
    "partner": false,
    "partner_categories": [],
    "selected_partner_ids": [],
    "partner_ids": [],
    "selected_partner_categories": [],
    "unreconciled": false,
    "rounding_unit": "decimals",
    "rounding_unit_names": {
        "decimals": [
            ".$",
            ""
        ],
    },
    "search_bar": false,
    "unfold_all": false,
    "unfolded_lines": [],
    "column_headers": [],
    "columns": [
        {
            "name": "A column",
            "column_group_key": "some_key",
            "expression_label": "a_column",
            "sortable": true,
            "figure_type": "string",
            "blank_if_zero": false,
            "style": ""
        },
    ],
    "column_groups": {"some_key": {"forced_options": {}, "forced_domain": []}
    },
    "custom_display_config": {},
    "filters": {},
    "user_groups": {},
}

const getReportInformationMockResponse = {
    "caret_options": {},
    "column_headers_render_data": {"level_colspan": [1], "level_repetitions": [1], "custom_subheaders": []},
    "column_groups_totals": {"some_key": {}},
    "context": {},
    "annotations": {},
    "lines": [
        {
            "id": "~account.report~14|~res.partner~1",
            "name": "A partner",
            "columns": [
                {
                    "auditable": false,
                    "blank_if_zero": false,
                    "column_group_key": "some_key",
                    "currency": null,
                    "currency_symbol": "",
                    "digits": 1,
                    "expression_label": "a_column",
                    "figure_type": "string",
                    "green_on_positive": false,
                    "has_sublines": false,
                    "is_zero": false,
                    "name": "",
                    "no_format": null,
                    "report_line_id": null,
                    "sortable": false
                },
            ],
            "level": 1,
            "trust": "normal",
            "unfoldable": true,
            "unfolded": false,
            "expand_function": "some_expand_function"
        },
        {
            "id": "~account.report~14|~res.partner~2",
            "name": "B partner",
            "columns": [
                {
                    "auditable": false,
                    "blank_if_zero": false,
                    "column_group_key": "some_key",
                    "currency": null,
                    "currency_symbol": "",
                    "digits": 1,
                    "expression_label": "a_column",
                    "figure_type": "string",
                    "green_on_positive": false,
                    "has_sublines": false,
                    "is_zero": false,
                    "name": "",
                    "no_format": null,
                    "report_line_id": null,
                    "sortable": false
                },
            ],
            "level": 1,
            "trust": "normal",
            "unfoldable": true,
            "unfolded": false,
            "expand_function": "some_expand_function"
        },
    ],
    "warnings": {},
    "report": { "company_name": "YourCompany", "company_country_code": "US", "company_currency_symbol": "$", "name": "A report", "root_report_id": "account.report()"}
}

const getExpandedLinesMockResponse = [
    {
        "id": "~account.report~14|~res.partner~1|0~account.move.line~1",
        "parent_id": "~account.report~14|~res.partner~1",
        "name": "first move line",
        "columns": [
            {
                "auditable": false,
                "blank_if_zero": false,
                "column_group_key": "some_key",
                "currency": null,
                "currency_symbol": "$",
                "digits": 1,
                "expression_label": "a_column",
                "figure_type": "string",
                "green_on_positive": false,
                "has_sublines": false,
                "is_zero": false,
                "name": "first value",
                "no_format": "first value",
                "report_line_id": null,
                "sortable": false
            },
        ],
        "level": 3
    },
    {
        "id": "~account.report~14|~res.partner~1|0~account.move.line~11",
        "parent_id": "~account.report~14|~res.partner~1",
        "name": "second move line",
        "columns": [
            {
                "auditable": false,
                "blank_if_zero": false,
                "column_group_key": "some_key",
                "currency": null,
                "currency_symbol": "$",
                "digits": 1,
                "expression_label": "a_column",
                "figure_type": "string",
                "green_on_positive": false,
                "has_sublines": false,
                "is_zero": false,
                "name": "second value",
                "no_format": "second value",
                "report_line_id": null,
                "sortable": false
            },
        ],
        "level": 3
    },
]


test("Test unfold loaded line", async() => {
    async function mockRpcReport({ method, model }) {
        if (model === 'account.report') {
            if (method === 'get_options') {
                return getOptionMockResponse;
            }
            if (method === 'get_report_information') {
                return getReportInformationMockResponse;
            }
            if (method === 'get_expanded_lines') {
                mockRpcReport.getExpandedLineCallCount = (mockRpcReport.getExpandedLineCallCount || 0) + 1;
                return getExpandedLinesMockResponse;
            }
            if (method === "get_annotations") {
                return [];
            }
            if (method === "sort_lines") {
                return [3, 0, 1, 2];
            }
        }
    };
    onRpc(mockRpcReport);

    await mountWithCleanup(WebClient);
    await getService("action").doAction({
        type: "ir.actions.client",
        tag: "account_report",
        params: {},
    })

    await click(".btn_foldable:first");
    await contains(".unfolded", { count: 1 });
    await click(".btn_foldable:first");
    await contains(".unfolded", { count: 0 });
    await click(".btn_foldable:first");
    await contains(".unfolded", { count: 1 });
    await click(".btn_foldable:first");
    await contains(".unfolded", { count: 0 });

    // Only one call to get_expanded_lines, as we unfolded/folded/unfolded the same line
    expect(mockRpcReport.getExpandedLineCallCount).toEqual(1);

    await click(".btn_sortable");
    await animationFrame();
    const lines = queryAll(".line_name");
    expect(lines[0].textContent).toBe("B partner");
    expect(lines[1].textContent).toBe("A partner");
    await contains("div.name:contains('first move line')", {count: 0});
    await contains("div.name:contains('second move line')", {count: 0});
});

test("Unfold lines answered out of order", async () => {
    // The lower line is still waiting for the server when the upper one, unfolded after it, gets its children
    const lowerLineAnswer = new Deferred();
    onRpc(async ({ args, method, model }) => {
        if (model === "account.report") {
            if (method === "get_options") {
                return getOptionMockResponse;
            }
            if (method === "get_report_information") {
                return getReportInformationMockResponse;
            }
            if (method === "get_expanded_lines") {
                const lineId = args[2];
                const partnerName = lineId.endsWith("~1") ? "A" : "B";
                if (partnerName === "B") {
                    await lowerLineAnswer;
                }
                return [{
                    ...getExpandedLinesMockResponse[0],
                    id: `${lineId}|0~account.move.line~1`,
                    parent_id: lineId,
                    name: `${partnerName} move line`,
                }];
            }
            if (method === "get_annotations") {
                return [];
            }
        }
    });

    await mountWithCleanup(WebClient);
    await getService("action").doAction({
        type: "ir.actions.client",
        tag: "account_report",
        params: {},
    });

    await click(".btn_foldable:eq(1)");
    await click(".btn_foldable:first");
    await contains(".unfolded", { count: 1 });
    lowerLineAnswer.resolve();
    await contains(".line_name:contains('B move line')");
    expect(queryAll(".line_name").map((line) => line.textContent)).toEqual([
        "A partner",
        "A move line",
        "B partner",
        "B move line",
    ]);
});

test("can execute account report download actions", async function () {
    patchWithCleanup(download, {
        _download: async ({ url, data }) => {
            expect.step(url);
            expect(data).toEqual(
                {
                    model: "some_model",
                    options: {
                        someOption: true,
                    },
                    output_format: "pdf",
                },
                { message: "should give the correct data" }
            );
            return Promise.resolve();
        },
    });

    await mountWithCleanup(WebClient);
    await getService("action").doAction({
        data: {
            model: "some_model",
            options: {
                someOption: true,
            },
            output_format: "pdf",
        },
        type: "ir_actions_account_report_download",
    });

    expect.verifySteps(["/account_reports"]);
});
