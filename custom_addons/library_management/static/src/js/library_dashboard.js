/** @odoo-module **/

import { Component, xml } from "@odoo/owl";
import { registry } from "@web/core/registry";

export class LibraryDashboardBanner extends Component {
    static template = "library_management.LibraryDashboardBanner";
    static props = {};

    setup() {}
}

registry.category("actions").add("library_dashboard_banner_action", LibraryDashboardBanner);
