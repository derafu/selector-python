Example
=======

A common use of selectors is to map documents that come from different
sources (for example, orders from several e-commerce platforms) to a single
structure. The mapping is data, so supporting a new source means adding a
new mapping, not new code.

Mapping an order to an invoice
------------------------------

The mapping says where each invoice field is in the order. The keys of the
mapping are where the value is written, using the same selector syntax:

.. code-block:: python

    from derafu_selector import selector

    ORDER_TO_INVOICE = {
        'receiver.name': 'customer.name',
        'receiver.tax_id': 'customer.tax_id',
        'receiver.email': 'customer.email||"no-reply@example.com"',
        'receiver.activity': 'meta[key=activity:value]',
        'reference': '"Order #"(id)',
        'delivery': '((shipping.method) = "pickup" ? ("Pickup") : ("Delivery"))',
        'skus': '$.items[*].sku',
    }


    def order_to_invoice(order: dict[str, object]) -> dict[str, object]:
        invoice: dict[str, object] = {}
        for target, source in ORDER_TO_INVOICE.items():
            value = selector(order, source)
            if value is not None:
                selector(invoice, target, value)
        return invoice

With the order from :doc:`gettingstarted.syntax`:

.. code-block:: python

    order_to_invoice(order)

.. code-block:: python

    {
        'receiver': {
            'name': 'ACME SpA',
            'tax_id': '76192083-9',
            'email': 'no-reply@example.com',
            'activity': 'Software',
        },
        'reference': 'Order #1042',
        'delivery': 'Pickup',
        'skus': ['A-1', 'B-7'],
    }

The mapping can be stored in a database or a configuration file, one per
source, and loaded when an order arrives.

Finding why a selector fails
----------------------------

When a selector returns ``None`` (or a write returns ``False``) and it
should not, call it again with ``debug=True`` to see the exception:

.. code-block:: python

    selector(order, 'customer.name.first', 'ACME')   # False
    selector(order, 'customer.name.first', 'ACME', debug=True)
    # NotAssignableError: 'str' object does not support key assignment

    selector(order, 'jmespath:items[')               # None
    selector(order, 'jmespath:items[', debug=True)
    # jmespath.exceptions.IncompleteExpressionError: Invalid jmespath
    # expression: Incomplete expression: ...

``debug`` only shows errors: a selector that is valid but does not match
the data (a key that does not exist, a lookup without matches) still
returns ``None``.
