Selector syntax
===============

All the examples on this page read from this dictionary:

.. code-block:: python

    from derafu_selector import selector

    order = {
        'id': 1042,
        'customer': {'name': 'ACME SpA', 'tax_id': '76192083-9', 'email': None},
        'shipping': {'method': 'pickup'},
        'items': [
            {'sku': 'A-1', 'name': 'Keyboard', 'qty': 2, 'price': 15000},
            {'sku': 'B-7', 'name': 'Mouse', 'qty': 1, 'price': 8000},
        ],
        'meta': [
            {'key': 'activity', 'value': 'Software'},
            {'key': 'city', 'value': 'Santiago'},
        ],
        'tags': ['vip', 'b2b'],
    }

Keys
----

A key, or a path of keys separated by dots:

.. code-block:: python

    selector(order, 'id')               # 1042
    selector(order, 'customer.name')    # 'ACME SpA'

If a value along the path is not a dictionary, reading stops there and that
value is returned: ``customer.name.x`` returns ``'ACME SpA'``.

List elements
-------------

An element of a list by its index (starting at 0). The path can continue
after the index:

.. code-block:: python

    selector(order, 'items[1]')         # {'sku': 'B-7', 'name': 'Mouse', ...}
    selector(order, 'items[0].name')    # 'Keyboard'

An index that does not exist returns ``None``.

Lookup in a list of dictionaries
--------------------------------

``list[key=value:result_key]`` finds the first dictionary of the list whose
``key`` equals ``value`` and returns its ``result_key``. It is useful for
"key/value" lists, common in e-commerce platforms:

.. code-block:: python

    selector(order, 'meta[key=activity:value]')   # 'Software'
    selector(order, 'meta[key=foo:value]')    # None: no element matches

``value`` is compared as text and may contain letters, digits, ``_``,
spaces and ``-``. The path can continue after the lookup, as in
``list[key=value:child].name``.

Literal strings and concatenation
---------------------------------

Text in double quotes is returned as is. Selectors in parentheses and
literal strings written one after the other are concatenated as text:

.. code-block:: python

    selector(order, '"Order #"(id)')                      # 'Order #1042'
    selector(order, '(customer.name)" - "(customer.tax_id)')
    # 'ACME SpA - 76192083-9'

Alternatives
------------

``||`` returns the first alternative that is neither ``None`` nor an empty
string. The last alternative is usually a literal default value:

.. code-block:: python

    selector(order, 'customer.email||"no-reply@example.com"')
    # 'no-reply@example.com'

Values such as ``0`` and ``False`` count as values, so they are returned.

Ternary IF
----------

``((condition) operator "value" ? (if_true) : (if_false))`` reads the
``condition`` selector, compares it with ``value`` and then reads
``if_true`` or ``if_false``. Each part is a selector, so it can also be a
literal string or contain alternatives:

.. code-block:: python

    selector(order, '((shipping.method) = "pickup" ? ("Pickup") : ("Delivery"))')
    # 'Pickup'

Operators:

====================  ========================================================
Operator              True when
====================  ========================================================
``=``, ``==``         The value is equal to ``value``.
``!=``, ``<>``        The value is not equal to ``value``.
``>``, ``>=``         The value is greater (or equal) than ``value``.
``<``, ``<=``         The value is less (or equal) than ``value``.
``contains``          A list contains ``value``, or a text contains it.
``length``            A list or a text has ``value`` elements or characters.
``is``                ``value`` is ``"None"`` and the value is ``None``, or
                      ``value`` is ``"not None"`` and it is not.
====================  ========================================================

.. code-block:: python

    selector(order, '((tags) contains "vip" ? ("yes") : ("no"))')             # 'yes'
    selector(order, '((items) length "2" ? ("two") : ("other"))')             # 'two'
    selector(order, '((customer.email) is "None" ? ("missing") : ("ok"))')    # 'missing'

.. warning::

    Comparisons are made **between texts**, not numbers. ``"1042" > "999"``
    is false because the text ``"1042"`` sorts before ``"999"``:

    .. code-block:: python

        selector(order, '((id) > "999" ? ("big") : ("small"))')   # 'small'

    Use the comparison operators with numbers only when both have the same
    number of digits.

An unknown operator, or an operator that does not apply to the value (for
example, ``length`` on a number), makes the IF return ``None``.

JSONPath
--------

A selector that starts with ``$.`` is a `JSONPath
<https://goessner.net/articles/JsonPath/>`_ query. A single result is
returned as the value itself; several results, as a list; no results, as
``None``:

.. code-block:: python

    selector(order, '$.items[*].sku')                # ['A-1', 'B-7']
    selector(order, '$.items[?(@.qty > 1)].name')    # 'Keyboard'
    selector(order, '$.nothing')                     # None

JMESPath
--------

A selector that starts with ``jmespath:`` is a `JMESPath
<https://jmespath.org>`_ query, with the same rules for the results (an
empty list is returned as ``None``):

.. code-block:: python

    selector(order, 'jmespath:items[].qty')                    # [2, 1]
    selector(order, 'jmespath:items[?price > `10000`].sku')    # 'A-1'

Unlike the ternary IF, JMESPath compares numbers as numbers.

Combining forms
---------------

JSONPath and JMESPath queries can be used inside parentheses, in
alternatives and in IF conditions:

.. code-block:: python

    selector(order, '"First SKU: "($.items[0].sku)')     # 'First SKU: A-1'
    selector(order, 'jmespath:customer.phone||"none"')   # 'none'
