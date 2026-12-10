import { _t } from "@web/core/l10n/translation";
import { ProjectProjectListRenderer } from "@project/views/project_project_list/project_project_list_renderer";

export class DatabasesViewButton extends ProjectProjectListRenderer.components.ViewButton {
    async onClick(ev, newWindow) {
        // TODO: in master, change type="button" name="open_settings"
        const isSettings =
            this.clickParams.name === "action_open_self" &&
            this.clickParams.type === "object" &&
            this.props.record;
        if (!isSettings) {
            return super.onClick(ev, newWindow);
        }

        if (this.props.tag === "a") {
            ev.preventDefault();
        }

        const record = this.props.record;
        const root = record.model.root;
        const resIds = await root.getResIds();

        const action = {
            type: "ir.actions.act_window",
            res_model: record.resModel,
            res_id: record.resId,
            views: [[false, "form"]],
            context: {
                ...root.context,
                // build a context similar to what doActionButton would do
                active_model: record.resModel,
                active_id: record.resId,
                active_ids: [record.resId],
            },
        };
        const options = {
            newWindow,
            props: {
                resId: record.resId,
                resIds, // how the pager enables previous/next buttons
            },
        };
        this.env.services.action.doAction(action, options);
    }
}

export class DatabasesProjectListRenderer extends ProjectProjectListRenderer {
    static components = {
        ...ProjectProjectListRenderer.components,
        ViewButton: DatabasesViewButton,
    };

    getColumnClass(column) {
        const superColumnClass = super.getColumnClass(column) || "";
        if (column.widget === "selection" && column.name.startsWith("database_kpi_properties.")) {
            return `${superColumnClass || ""} text-center`;
        }
        return superColumnClass;
    }

    getFieldClass(column) {
        const superFieldClass = super.getFieldClass(column);
        if (column.widget === "selection" && column.name.startsWith("database_kpi_properties.")) {
            return `${superFieldClass || ""} text-center fs-5`;
        }
        return superFieldClass;
    }

    makeTooltip(column) {
        const tooltip = JSON.parse(super.makeTooltip(column));

        if (column.name.startsWith("database_kpi_properties.")) {
            const propertyName = column.name.substr(24);
            if (propertyName.startsWith("account_journal_type_")) {
                tooltip.field.label = _t("Draft entries in journal %(journal_name)s", { journal_name: tooltip.field.label });
            } else if (propertyName.startsWith("account_return_")) {
                tooltip.field.label = _t("Tax return %(return_name)s", { return_name: tooltip.field.label });
            } else if (propertyName.startsWith("mail_activity_type_")) {
                tooltip.field.label = _t("Planned activities of type %(return_name)s", { return_name: tooltip.field.label });
            }
        }

        return JSON.stringify(tooltip);
    }
}
