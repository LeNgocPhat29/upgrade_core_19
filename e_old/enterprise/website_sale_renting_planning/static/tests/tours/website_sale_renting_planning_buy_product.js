import { registry } from "@web/core/registry";
import * as tourUtils from "@website_sale/js/tours/tour_utils";

registry.category("web_tour.tours").add('website_sale_renting_planning_buy_product', {
    steps: () => [
        {
            content: "Open product page",
            trigger: '.oe_product_image_link[title="Product Renting Planning"]',
            expectUnloadPage: true,
            run: "click",
        },
        {
            content: "Check if the product is Product Renting Planning",
            trigger: 'h1:contains("Product Renting Planning")',
        },
        {
            content: "Check if product recurrence is displayed",
            trigger: '.o_renting_unit:contains("day")',
        },
        {
            content: "Check if rental date is displayed",
            trigger: '.o_website_sale_daterange_picker .attribute_name strong:contains("Rental Period")',
        },
        {
            content: "Check if warning message exists",
            trigger: 'span[name="renting_warning_message"]:contains("The product is not available for the following time period(s):")',
        },
        {
            content: "Check if the buy button is disabled",
            trigger: '#product_detail form #add_to_cart.disabled',
        },
        {
            content: "Select rental start date",
            trigger: '#rental_product_start_date',
            run: "click",
        },
        {
            content: "Check a selected cell is unavailable",
            trigger: '.o_date_item_cell.o_selected.o_daterangepicker_danger',
        },
        {
            content: "Select second last date as new start date",
            trigger: '.o_date_item_cell',
            run: () => {
                const cells = Array.from(document.querySelectorAll('.o_date_item_cell:not(.o_daterangepicker_danger)'));
                cells[cells.length - 2].click();
            },
        },
        {
            content: "Select last date as new end date",
            trigger: '.o_date_item_cell',
            run: () => {
                const cells = Array.from(document.querySelectorAll('.o_date_item_cell:not(.o_daterangepicker_danger)'));
                cells[cells.length - 1].click();
            },
        },
        {
            content: "Click outside the date picker to close it and save the selected dates",
            trigger: '#wrapwrap',
            run: "click",
        },
        {
            content: "Click the buy button",
            trigger: '#product_detail form #add_to_cart:not(.disabled)',
            run: "click",
        },
        {
            content: "Click the view cart button",
            trigger: 'a:contains("View Cart")',
            expectUnloadPage: true,
            run: "click",
        },
        {
            content: "Click the pay with demo button",
            trigger: 'button:contains("Pay with demo")',
            run: "click",
        },
        {
            content: "Pay with demo",
            trigger: 'button[name="o_payment_submit_button"]',
            expectUnloadPage: true,
            run: "click",
        },
    ]
});

registry.category("web_tour.tours").add("website_sale_renting_planning_unavailable_period_website_tz", {
    steps: () => [
        {
            content: "Select Product Renting Planning",
            trigger: '.oe_product_cart:first a:contains("Product Renting Planning")',
            run: "click",
            expectUnloadPage: true,
        },
        tourUtils.waitForInteractionToLoad(),
        {
            content: "Pick an end date overlapping the shift",
            trigger: "input[name=renting_end_date]",
            run: "edit 03/13/2999 02:00:00 PM && press Tab",
        },
        {
            content: "Pick a start date overlapping the shift",
            trigger: "input[name=renting_start_date]",
            run: "edit 03/13/2999 01:00:00 PM && press Tab",
        },
        {
            content: "Check the unavailable period is displayed in the website timezone",
            trigger:
                "span[name='renting_warning_message']:contains('From 03/13/2999 01:30:00 PM to 03/13/2999 04:30:00 PM')",
        },
    ],
});
