import { Chatter } from "@mail/chatter/web_portal/chatter";
import { useEffect } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";

patch(Chatter.prototype, {
    setup() {
        super.setup();
        this.attachmentUploadService = useService("mail.attachment_upload");
        useEffect(
            (thread, isApplicant) => {
                if (!isApplicant) {
                    return;
                }
                return this.attachmentUploadService.onFileUploaded(thread, () =>
                    this.reloadParentView()
                );
            },
            () => [this.state.thread, this.state.thread?.model === "hr.applicant"]
        );
    },
});
