from __future__ import annotations

from datetime import date
from decimal import Decimal

import psycopg2
from psycopg2.extras import RealDictCursor


DB_CONFIG = {
    "host": "192.168.3.178",
    "port": 5432,
    "user": "postgres",
    "password": "123",
    "dbname": "postgres",
}

PREFIX = "OS-M260099-P6-"


def dec(value: str | int | float | None) -> Decimal | None:
    if value in (None, ""):
        return None
    return Decimal(str(value))


IMAGE_ROWS = [
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "U2-02",
        "part_name": "上垫脚",
        "material": "45#",
        "length": dec("264"),
        "width": dec("37"),
        "height": dec("38"),
        "quantity": dec("2"),
        "theoretical_weight": dec("254.4"),
        "heat_treatment": None,
        "accounting_unit_price": None,
        "accounting_heat_treatment_fee": dec("0"),
        "accounting_process": "M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "U2-03",
        "part_name": "上垫脚",
        "material": "45#",
        "length": dec("264"),
        "width": dec("37"),
        "height": dec("38"),
        "quantity": dec("1"),
        "theoretical_weight": dec("192.3"),
        "heat_treatment": None,
        "accounting_unit_price": None,
        "accounting_heat_treatment_fee": dec("0"),
        "accounting_process": "M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "U2-04",
        "part_name": "上垫脚",
        "material": "45#",
        "length": dec("264"),
        "width": dec("37"),
        "height": dec("38"),
        "quantity": dec("1"),
        "theoretical_weight": dec("192.3"),
        "heat_treatment": None,
        "accounting_unit_price": None,
        "accounting_heat_treatment_fee": dec("0"),
        "accounting_process": "M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "PS-01",
        "part_name": "上脱板",
        "material": "Cr12mov",
        "length": dec("234"),
        "width": dec("225"),
        "height": dec("88.8"),
        "quantity": dec("1"),
        "theoretical_weight": dec("5.8"),
        "heat_treatment": "HRC56~58",
        "accounting_unit_price": None,
        "accounting_heat_treatment_fee": dec("0"),
        "accounting_process": "PTR-WE-M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "PS-02",
        "part_name": "上脱板",
        "material": "Cr12mov",
        "length": dec("30.1"),
        "width": dec("70"),
        "height": dec("30.67"),
        "quantity": dec("1"),
        "theoretical_weight": dec("6.1"),
        "heat_treatment": "HRC56~58",
        "accounting_unit_price": dec("3.9"),
        "accounting_heat_treatment_fee": dec("190.32"),
        "accounting_process": "PTR-WE-YM-EDM-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "PS-03",
        "part_name": "上脱板",
        "material": "Cr12mov",
        "length": dec("30.1"),
        "width": dec("70"),
        "height": dec("30.67"),
        "quantity": dec("1"),
        "theoretical_weight": dec("8.2"),
        "heat_treatment": "HRC56~58",
        "accounting_unit_price": dec("3.9"),
        "accounting_heat_treatment_fee": dec("223.86"),
        "accounting_process": "PTR-WE-YM-EDM-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "DIE2-02",
        "part_name": "上模板",
        "material": "Cr12mov",
        "length": dec("60"),
        "width": dec("78"),
        "height": dec("90.65"),
        "quantity": dec("1"),
        "theoretical_weight": dec("7.8"),
        "heat_treatment": "HRC56~58",
        "accounting_unit_price": dec("3.9"),
        "accounting_heat_treatment_fee": dec("30.42"),
        "accounting_process": "PTR-M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "DIE2-03",
        "part_name": "上模板",
        "material": "Cr12mov",
        "length": dec("43.6"),
        "width": dec("78"),
        "height": dec("90.65"),
        "quantity": dec("1"),
        "theoretical_weight": dec("5.9"),
        "heat_treatment": "HRC56~58",
        "accounting_unit_price": dec("3.9"),
        "accounting_heat_treatment_fee": dec("23.01"),
        "accounting_process": "PTR-M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "DIE2-04",
        "part_name": "上模板",
        "material": "Cr12mov",
        "length": dec("43.6"),
        "width": dec("78"),
        "height": dec("90.65"),
        "quantity": dec("1"),
        "theoretical_weight": dec("7.8"),
        "heat_treatment": "HRC56~58",
        "accounting_unit_price": dec("3.9"),
        "accounting_heat_treatment_fee": dec("30.42"),
        "accounting_process": "PTR-M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史清单",
        "mold_no": "M260099-P6",
        "part_no": "DIE2-05",
        "part_name": "上模板",
        "material": "Cr12mov",
        "length": dec("60"),
        "width": dec("78"),
        "height": dec("90.65"),
        "quantity": dec("1"),
        "theoretical_weight": dec("7.9"),
        "heat_treatment": "HRC56~58",
        "accounting_unit_price": dec("3.9"),
        "accounting_heat_treatment_fee": dec("30.81"),
        "accounting_process": "PTR-M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
    {
        "source_no": "历史表单",
        "mold_no": "M260099-P6",
        "part_no": "DIE-02",
        "part_name": "下模板",
        "material": "Cr12mov",
        "length": dec("230"),
        "width": dec("205"),
        "height": dec("54.5"),
        "quantity": dec("1"),
        "theoretical_weight": dec("7.9"),
        "heat_treatment": "HRC56~58",
        "accounting_unit_price": dec("3.9"),
        "accounting_heat_treatment_fee": dec("30.81"),
        "accounting_process": "PTR-WE-M-QC",
        "accounting_processing_fee": None,
        "total_amount": None,
        "request_line_remark": None,
        "required_ship_date": date(2026, 1, 14),
        "required_receive_date": date(2026, 1, 28),
    },
]


def main() -> None:
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    select order_no
                    from outsource_order
                    where order_no like %s
                    order by order_no
                    """,
                    (PREFIX + "%",),
                )
                existing_order_nos = {row["order_no"] for row in cur.fetchall()}

                next_index = 1
                generated_order_nos: list[str] = []
                for row in IMAGE_ROWS:
                    while f"{PREFIX}{next_index:03d}" in existing_order_nos:
                        next_index += 1
                    order_no = f"{PREFIX}{next_index:03d}"
                    generated_order_nos.append(order_no)
                    existing_order_nos.add(order_no)
                    next_index += 1

                    cur.execute(
                        """
                        insert into outsource_order (
                            order_no, source_no, mold_no, part_no, part_name,
                            material, length, width, height, quantity,
                            theoretical_weight, heat_treatment,
                            accounting_unit_price, accounting_heat_treatment_fee,
                            accounting_process, accounting_processing_fee,
                            total_amount, currency, outsource_scope,
                            request_line_remark, required_ship_date, required_receive_date,
                            status, priority, quality_status,
                            created_at, updated_at, is_deleted
                        )
                        values (
                            %(order_no)s, %(source_no)s, %(mold_no)s, %(part_no)s, %(part_name)s,
                            %(material)s, %(length)s, %(width)s, %(height)s, %(quantity)s,
                            %(theoretical_weight)s, %(heat_treatment)s,
                            %(accounting_unit_price)s, %(accounting_heat_treatment_fee)s,
                            %(accounting_process)s, %(accounting_processing_fee)s,
                            %(total_amount)s, 'CNY', 'part',
                            %(request_line_remark)s, %(required_ship_date)s, %(required_receive_date)s,
                            0, 0, 0,
                            now(), now(), 0
                        )
                        """,
                        {"order_no": order_no, **row},
                    )

                cur.execute(
                    """
                    select
                        id, order_no, source_no, mold_no, part_no, part_name,
                        material, length, width, height, quantity,
                        theoretical_weight, heat_treatment,
                        accounting_unit_price, accounting_heat_treatment_fee,
                        accounting_process, accounting_processing_fee,
                        total_amount, request_line_remark,
                        required_ship_date, required_receive_date
                    from outsource_order
                    where order_no = any(%s)
                    order by order_no
                    """,
                    (generated_order_nos,),
                )
                inserted = cur.fetchall()

        print(f"inserted_count={len(inserted)}")
        for row in inserted:
            print(dict(row))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
