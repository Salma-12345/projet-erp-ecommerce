{
    "name": "SmartTech Store - SAV intelligent",
    "version": "19.0.1.0.0",
    "license": "LGPL-3",
    "depends": ["base", "mail", "website", "website_sale",
                "sale_management", "stock", "account"],
    "data": [
        "security/ir.model.access.csv",
        "data/sav_category_data.xml",
        "views/sav_ticket_provisoire.xml",
    ],
    "application": True,
}
