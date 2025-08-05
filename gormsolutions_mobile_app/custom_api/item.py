import frappe
from erpnext.stock.utils import get_stock_balance
from frappe import throw, msgprint, _

@frappe.whitelist()
def get_item_details(limit, offset, search=None, user=None):
    """
    Fetch item details based on filters, user permissions, and stock information.
    """
    current_user = frappe.session.user

    # Fetch all warehouses from User Permissions
    user_permissions = frappe.get_all(
        "User Permission",
        filters={"user": current_user, "allow": "Warehouse"},
        fields=["for_value"]
    )
    allowed_warehouses = [perm["for_value"] for perm in user_permissions]
    
    if not allowed_warehouses:
        frappe.throw(_("No warehouses found in User Permissions. Please set them."))
    
    # Fetch allowed Item Groups
    allowed_item_groups = frappe.get_all(
        "User Permission",
        filters={"user": current_user, "allow": "Item Group"},
        fields=["for_value"]
    )
    allowed_group_names = [group["for_value"] for group in allowed_item_groups]

    # Fetch allowed Price List
    price_list_permissions = frappe.get_all(
        "User Permission",
        filters={"user": current_user, "allow": "Price List"},
        fields=["for_value"]
    )
    price_lists = [perm["for_value"] for perm in price_list_permissions]
    
    if not price_lists:
        frappe.throw(_("No price list found. Please set it in User Permissions."))
    price_list = price_lists[0]

    # Fetch all child item groups under allowed groups
    item_groups_to_filter = allowed_group_names[:]
    if allowed_group_names:
        child_groups = frappe.get_all(
            "Item Group",
            filters={"parent_item_group": ["in", allowed_group_names]},
            fields=["name"]
        )
        item_groups_to_filter.extend([group["name"] for group in child_groups])

    # Prepare filters for fetching items
    filters = [["disabled", "=", 0]]
    if search:
        filters.append(["item_name", "like", f"%{search}%"])
    if item_groups_to_filter:
        filters.append(["item_group", "in", item_groups_to_filter])

    # Fetch items based on filters
    item_details = frappe.get_all(
        "Item",
        filters=filters,
        fields=["item_code", "item_name", "description", "image", "item_group", "stock_uom"],
        start=offset,
        page_length=limit,
    )

    # Enrich item details with stock and price information
    for item in item_details:
        warehouse_stock = []
        
        if "empty" in item["item_code"].lower():
            stock_total = 0  # Reset stock total for 'empty' items
            for warehouse in allowed_warehouses:
                if "empty" in warehouse.lower():  # Only pick warehouses containing 'Empty'
                    stock_balance = get_stock_balance(item["item_code"], warehouse) or 0.00
                    stock_total = stock_balance  # Do not aggregate, just set the stock
                    warehouse_stock.append({
                        "warehouse_name": warehouse,
                        "stock": stock_balance
                    })
        else:
            stock_total = 0
            for warehouse in allowed_warehouses:
                stock_balance = get_stock_balance(item["item_code"], warehouse) or 0.00
                stock_total += stock_balance
                warehouse_stock.append({
                    "warehouse_name": warehouse,
                    "stock": stock_balance
                })
        
        item["stock"] = stock_total
        item["other_warehouse_stock"] = warehouse_stock

        # Get item price from the price list
        item["price"] = frappe.get_value(
            "Item Price",
            {"item_code": item["item_code"], "selling": 1, "price_list": price_list},
            "price_list_rate"
        ) or 0.00

    return item_details


@frappe.whitelist(allow_guest = True)
def get_item_details_offline(limit=None,offset=None,search=None):
    
    # filters=[['item_name','like','%'+search+'%']]
    
    item_details = frappe.get_all('Item',
    fields=['item_code', 'item_name','description','stock_uom'],    
    start=offset,
    page_length=limit
    )
    item_stock_details = frappe.get_all('Bin',
    fields=['warehouse', 'actual_qty','item_code'],    
    start=offset,
    page_length=limit
    )
    item_price_details = frappe.get_all('Item Price',
    filters={"selling":1},
    fields=['item_code', 'item_name','price_list_rate','currency'],    
    start=offset,
    page_length=limit
    )
    # return item_details
    return {
        "item_details":item_details,
        "item_stock_details":item_stock_details,
        "item_price_details":item_price_details
    }
    
@frappe.whitelist(allow_guest = True)
def get_item_warehouse_offline(limit=None,offset=None,search=None):
    current_user = frappe.session.user
    # default_warehouse = None

    # Fetch default warehouse exclusively from User Permissions
    user_permissions = frappe.get_all(
        "User Permission",
        filters={"user": current_user},
        fields=["for_value"]
    )
    default_warehouse = [perm["for_value"] for perm in user_permissions]
    
    return user_permissions


# jdsgjfsdjfcjxbcbvk
import frappe
from erpnext.stock.utils import get_stock_balance
from frappe import _

@frappe.whitelist()
def get_item_details_expiry(limit, offset, search=None, user=None):
    current_user = user or frappe.session.user

    # 1. Get allowed warehouses
    allowed_warehouses = [
        p["for_value"]
        for p in frappe.get_all(
            "User Permission",
            filters={"user": current_user, "allow": "Warehouse"},
            fields=["for_value"]
        )
    ]
    if not allowed_warehouses:
        frappe.throw(_("No warehouses found in User Permissions. Please set them."))

    # 2. Get allowed item groups and children
    allowed_group_names = [
        g["for_value"]
        for g in frappe.get_all(
            "User Permission",
            filters={"user": current_user, "allow": "Item Group"},
            fields=["for_value"]
        )
    ]
    item_groups_to_filter = allowed_group_names[:]
    if allowed_group_names:
        child_groups = frappe.get_all(
            "Item Group",
            filters={"parent_item_group": ["in", allowed_group_names]},
            fields=["name"]
        )
        item_groups_to_filter.extend([g["name"] for g in child_groups])

    # 3. Get allowed price list
    price_lists = [
        p["for_value"]
        for p in frappe.get_all(
            "User Permission",
            filters={"user": current_user, "allow": "Price List"},
            fields=["for_value"]
        )
    ]
    if not price_lists:
        frappe.throw(_("No price list found. Please set it in User Permissions."))
    price_list = price_lists[0]

    # 4. Build item filters
    filters = [["disabled", "=", 0]]
    if search:
        filters.append(["item_name", "like", f"%{search}%"])
    if item_groups_to_filter:
        filters.append(["item_group", "in", item_groups_to_filter])

    # 5. Fetch items
    items = frappe.get_all(
        "Item",
        filters=filters,
        fields=[
            "item_code", "item_name", "description",
            "image", "item_group", "stock_uom", "has_expiry_date"
        ],
        start=offset,
        page_length=limit,
    )
    item_codes = [item["item_code"] for item in items]
    if not item_codes:
        return []

    # 6. Fetch non-expired batches with quantity > 0
    batches = frappe.db.sql("""
        SELECT
            batch.item AS item_code,
            batch.name AS batch_no,
            batch.expiry_date,
            batch.stock_uom,
            SUM(sle.actual_qty) AS batch_qty
        FROM
            `tabBatch` batch
            JOIN `tabStock Ledger Entry` sle ON sle.batch_no = batch.name
        WHERE
            batch.item IN %(item_codes)s
            AND (batch.expiry_date IS NULL OR batch.expiry_date >= CURDATE())
            AND sle.warehouse IN %(warehouses)s
        GROUP BY batch.name, batch.item, batch.expiry_date
        HAVING batch_qty > 0
        ORDER BY batch.expiry_date ASC
    """, {
        "item_codes": tuple(item_codes),
        "warehouses": tuple(allowed_warehouses),
    }, as_dict=True)

    # 7. Group batches by item
    batches_by_item = {}
    for b in batches:
        batches_by_item.setdefault(b["item_code"], []).append({
            "batch_no": b["batch_no"],
            "expiry_date": b["expiry_date"],
            "qty": b["batch_qty"],
            "stock_uom": b["stock_uom"]
        })

    # 8. Append warehouse stock, batches, and price to items
    for item in items:
        total_stock = 0
        warehouse_list = []

        for wh in allowed_warehouses:
            stock = get_stock_balance(item["item_code"], wh) or 0.0
            total_stock += stock
            warehouse_list.append({
                "warehouse": wh,
                "stock": stock
            })

        item["stock"] = total_stock
        item["warehouses"] = warehouse_list
        item["batches"] = batches_by_item.get(item["item_code"], []) if item.get("has_expiry_date") else []

        item["price"] = frappe.get_value(
            "Item Price",
            {
                "item_code": item["item_code"],
                "selling": 1,
                "price_list": price_list
            },
            "price_list_rate"
        ) or 0.0

    return items
