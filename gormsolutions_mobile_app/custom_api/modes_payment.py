import frappe

# @frappe.whitelist()
# def get_all_payment_modes():
#     # Fetch all enabled modes of payment
#     payment_modes = frappe.get_all(
#         "Mode of Payment",  # The doctype where payment modes are stored
#         filters={"enabled": 1},  # Filter to get only enabled modes of payment
#         fields=["name"]  # You can add other fields as necessary
#     )

#     # If no payment modes found, return an empty list
#     if not payment_modes:
#         return []

#     # Return the payment modes data
#     return payment_modes

@frappe.whitelist(allow_guest=True)
def get_all_payment_modes():
    try:
        # Get the current user
        current_user = frappe.session.user

        # Fetch User Permission records for 'Mode of Payment' allowed for the current user
        user_permission_records = frappe.get_all(
            'User Permission',
            filters={
                'user': current_user,
                'allow': 'Mode of Payment'
            },
            fields=['for_value']
        )

        # Extract allowed Mode of Payment names
        allowed_mode_names = [record['for_value'] for record in user_permission_records]

        # Define filters to fetch enabled 'Mode of Payment'
        filters = {'enabled': 1}

        # Apply User Permission filter if applicable
        if allowed_mode_names:
            filters['name'] = ['in', allowed_mode_names]

        # Fetch filtered Mode of Payment records
        mode_of_payment_list = frappe.get_all('Mode of Payment', filters=filters, fields=['name'])

        # Extract and format the list
        mode_of_payments = [{'name': mode.get('name')} for mode in mode_of_payment_list]

        return mode_of_payments
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Mode of Payment Error")
        return {"error": str(e)}
