_s(remark)
                or None,

            "order_type":
                order_type,

            # -------------------------------------------------
            # BILLING
            # -------------------------------------------------

            "billing_address_1":
                _s(billing_address_1),

            "billing_address_2":
                _s(billing_address_2)
                or None,

            "billing_pincode":
                _s(billing_pincode),

            "billing_state":
                _s(billing_state),

            "billing_city":
                _s(billing_city),

            # -------------------------------------------------
            # SHIPPING
            #
            # If Same as Billing:
            # billing values are copied here.
            # -------------------------------------------------

            "shipping_name":
                _s(shipping_name)
                or None,

            "shipping_phone":
                _s(shipping_phone)
                or None,

            "shipping_address_1":
                _s(shipping_address_1),

            "shipping_address_2":
                _s(shipping_address_2)
                or None,

            "shipping_pincode":
                _s(shipping_pincode),

            "shipping_state":
                _s(shipping_state),

            "shipping_city":
                _s(shipping_city),

            # -------------------------------------------------
            # FLAG
            # -------------------------------------------------

            "same_as_billing":
                same_as_billing,

            # -------------------------------------------------
            # STATUS
            # -------------------------------------------------

            "status":
                "CREATED",
        }


        # =================================================
        # SAVE
        # =================================================

        with st.spinner(
            "Creating Sales Order..."
        ):

            success, order_id, error = _create_order(
                order_data,
                st.session_state.so_items,
            )


        # =================================================
        # SUCCESS
        # =================================================

        if success:

            st.session_state.so_created_order_id = (
                order_id
            )

            st.session_state.so_success = True

            st.rerun()


        # =================================================
        # ERROR
        # =================================================

        else:

            st.error(
                f"❌ Sales Order creation failed: {error}"
            )
