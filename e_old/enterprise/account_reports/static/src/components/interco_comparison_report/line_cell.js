import { AccountReport } from "@account_reports/components/account_report/account_report";
import { AccountReportLineCell } from "@account_reports/components/account_report/line_cell/line_cell";

export class IntercoComparisonReportLineCell extends AccountReportLineCell {
    get cellClasses() {
        // Negative amounts are not displayed in red in this report
        return super.cellClasses.replace(" text-danger", "");
    }
}

AccountReport.registerCustomComponent(IntercoComparisonReportLineCell);
