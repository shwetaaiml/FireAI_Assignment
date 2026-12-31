
from decimal import Decimal


TAX_CONFIG = {

    "2024-25": {

        "new": {
            "standard_deduction": Decimal("75000"),

            "slabs": [
                (300000, Decimal("0.00")),
                (700000, Decimal("0.05")),
                (1000000, Decimal("0.10")),
                (1200000, Decimal("0.15")),
                (1500000, Decimal("0.20")),
                (None, Decimal("0.30"))
            ],

            "rebate_limit": Decimal("700000"),
            "max_rebate": Decimal("25000"),
            "rebate_resident_only": True,
            "section_80c_allowed": False
        },

        "old": {
            "standard_deduction": Decimal("50000"),

            "slabs": {
                "below_60": [
                    (250000, Decimal("0.00")),
                    (500000, Decimal("0.05")),
                    (1000000, Decimal("0.20")),
                    (None, Decimal("0.30"))
                ],

                "60_to_79": [
                    (300000, Decimal("0.00")),
                    (500000, Decimal("0.05")),
                    (1000000, Decimal("0.20")),
                    (None, Decimal("0.30"))
                ],

                "80_and_above": [
                    (500000, Decimal("0.00")),
                    (1000000, Decimal("0.20")),
                    (None, Decimal("0.30"))
                ]
            },

            "rebate_limit": Decimal("500000"),
            "max_rebate": Decimal("12500"),
            "rebate_resident_only": True,
            "section_80c_allowed": True,
            "section_80c_limit": Decimal("150000")
        }
    },


    "2025-26": {

        "new": {
            "standard_deduction": Decimal("75000"),

            "slabs": [
                (400000, Decimal("0.00")),
                (800000, Decimal("0.05")),
                (1200000, Decimal("0.10")),
                (1600000, Decimal("0.15")),
                (2000000, Decimal("0.20")),
                (2400000, Decimal("0.25")),
                (None, Decimal("0.30"))
            ],

            "rebate_limit": Decimal("1200000"),
            "max_rebate": Decimal("60000"),
            "rebate_resident_only": True,
            "section_80c_allowed": False
        },

        "old": {
            "standard_deduction": Decimal("50000"),

            "slabs": {
                "below_60": [
                    (250000, Decimal("0.00")),
                    (500000, Decimal("0.05")),
                    (1000000, Decimal("0.20")),
                    (None, Decimal("0.30"))
                ],

                "60_to_79": [
                    (300000, Decimal("0.00")),
                    (500000, Decimal("0.05")),
                    (1000000, Decimal("0.20")),
                    (None, Decimal("0.30"))
                ],

                "80_and_above": [
                    (500000, Decimal("0.00")),
                    (1000000, Decimal("0.20")),
                    (None, Decimal("0.30"))
                ]
            },

            "rebate_limit": Decimal("500000"),
            "max_rebate": Decimal("12500"),
            "rebate_resident_only": True,
            "section_80c_allowed": True,
            "section_80c_limit": Decimal("150000")
        }
    }
}


CESS_RATE = Decimal("0.04")
