import frappe

@frappe.whitelist()
def update_selling_price(item_code, uom, new_price):
    """
    Update the selling price in the Item Price document for a given item code and UOM.
    :param item_code: The item code for which the price needs to be updated.
    :param uom: The unit of measure for the item.
    :param new_price: The new selling price to be updated.
    """
    try:
        # Fetch the Item Price document for the given item code and UOM
        item_price = frappe.get_all(
            "Item Price",
            filters={
                "item_code": item_code,
                "uom": uom,
                "price_list": "Standard Selling"  # Assuming the price list is 'Standard Selling'
            },
            fields=["name"]
        )

        if not item_price:
            return {
                "status": "error",
                "message": f"No Item Price found for item code '{item_code}' and UOM '{uom}'."
            }

        # Get the first matching Item Price document
        item_price_doc = frappe.get_doc("Item Price", item_price[0]["name"])

        # Update the price_list_rate with the new price
        item_price_doc.price_list_rate = new_price
        item_price_doc.save()

        # Commit the transaction
        frappe.db.commit()

        return {
            "status": "success",
            "message": f"Selling price for item '{item_code}' with UOM '{uom}' updated to {new_price}."
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Error updating selling price")
        return {
            "status": "error",
            "message": f"An error occurred: {str(e)}"
        }
    

@frappe.whitelist()
def fetch_all_uoms():
    """
    Fetch all UOMs and Item Groups.
    :return: A dictionary containing lists of UOMs and Item Groups.
    """
    try:
        # Fetch UOMs
        uoms = frappe.get_all(
            "UOM",
            fields=["name", "must_be_whole_number", "enabled"]
        )

        # Fetch Item Groups
        item_groups = frappe.get_all(
            "Item Group",
            filters={"is_group": 0},  # only leaf groups if needed
            fields=["name"]
        )

        return {
            "status": "success",
            "uoms": uoms,
            "item_groups": item_groups
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Error fetching UOMs and Item Groups")
        return {
            "status": "error",
            "message": f"An error occurred: {str(e)}"
        }



import frappe
from frappe import _

@frappe.whitelist()
def get_item_uom_and_batch_details(item_code):
    if not item_code:
        frappe.throw(_("Item Code is required"))

    item = frappe.get_doc("Item", item_code)
    uom_details = []

    # Track UOMs already added (to avoid duplication)
    processed_uoms = set()

    # === Add stock UOM first ===
    stock_uom_price = frappe.get_value(
        "Item Price",
        {"item_code": item.item_code, "selling": 1, "uom": item.stock_uom},
        "price_list_rate"
    ) or 0.00

    uom_details.append({
        "uom": item.stock_uom,
        "conversion_factor": 1,
        "price": stock_uom_price
    })
    processed_uoms.add(item.stock_uom)

    # === Fetch additional UOMs and their prices ===
    conversion_details = frappe.get_all(
        "UOM Conversion Detail",
        filters={"parent": item.item_code},
        fields=["uom", "conversion_factor"]
    )

    for conv in conversion_details:
        uom = conv["uom"]
        if uom not in processed_uoms:
            price = frappe.get_value(
                "Item Price",
                {"item_code": item.item_code, "selling": 1, "uom": uom},
                "price_list_rate"
            ) or 0.00
            uom_details.append({
                "uom": uom,
                "conversion_factor": conv.get("conversion_factor", 1),
                "price": price
            })
            processed_uoms.add(uom)

    # === Get only one barcode for the item (if available) ===
    barcode = frappe.get_value(
        "Item Barcode",
        {"parent": item.item_code},
        "barcode"
    ) or ""

    return {
        "item_code": item.item_code,
        "item_name": item.item_name,
        "stock_uom": item.stock_uom,
        "stock_uom_price": stock_uom_price,
        "uom_details": uom_details,
        "barcode": barcode
    }



import frappe
import json

@frappe.whitelist()
def update_selling_prices(item_code, uom, new_price):
    """
    Update the selling price in the Item Price document for a given item code and UOM.

    :param item_code: The item code for which the price needs to be updated.
    :param uom: The unit of measure for the item price.
    :param new_price: The new selling price to be updated.
    """
    try:
        current_user = frappe.session.user

        # Fetch price lists permitted to the user
        user_permissions = frappe.get_all(
            "User Permission",
            filters={"user": current_user, "allow": "Price List"},
            fields=["for_value"]
        )
        price_lists = [perm["for_value"] for perm in user_permissions]

        if not price_lists:
            return {
                "status": "error",
                "message": f"No allowed Price List found for user {current_user}"
            }

        # Use the first allowed price list
        price_list = price_lists[0]

        # Update or create Item Price
        item_price = frappe.get_all(
            "Item Price",
            filters={
                "item_code": item_code,
                "uom": uom,
                "price_list": price_list
            },
            fields=["name"]
        )
        if item_price:
            item_price_doc = frappe.get_doc("Item Price", item_price[0]["name"])
        else:
            item_price_doc = frappe.new_doc("Item Price")
            item_price_doc.item_code = item_code
            item_price_doc.uom = uom
            item_price_doc.price_list = price_list

        item_price_doc.price_list_rate = new_price
        item_price_doc.save()
        frappe.db.commit()

        return {
            "status": "success",
            "message": f"Updated selling price for '{item_code}' in price list '{price_list}'."
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Error updating item price")
        return {
            "status": "error",
            "message": f"An error occurred: {str(e)}"
        }
