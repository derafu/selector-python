Usage
=====

Everything is imported from the package root:

.. code-block:: python

    from derafu_selector import selector

The same function, :func:`~derafu_selector.selector.selector`, reads and
writes. Whether it reads or writes depends on the ``value`` argument.

Reading
-------

Without ``value``, the selector is read from the dictionary and the value
found is returned, whatever its type (as in a JSON document):

.. code-block:: python

    data = {'customer': {'name': 'ACME SpA', 'email': None}, 'id': 1042}

    selector(data, 'customer.name')    # 'ACME SpA'
    selector(data, 'id')               # 1042
    selector(data, 'customer.phone')   # None: the key does not exist

When the value cannot be read (the key does not exist, the selector is not
valid or the data has another shape), ``None`` is returned. If the selector
itself is ``None``, ``None`` is returned without reading anything; this is
convenient when the selector comes from a configuration that may not define
it.

Writing
-------

With ``value``, the value is written at the path of the selector and the
result is ``True`` if it was written or ``False`` if not. Writing only
supports key paths (``a.b.c``); missing intermediate keys are created as
dictionaries:

.. code-block:: python

    invoice = {}

    selector(invoice, 'receiver.name', 'ACME SpA')   # True
    invoice                                          # {'receiver': {'name': 'ACME SpA'}}

    selector({'receiver': 'text'}, 'receiver.name', 'ACME SpA')   # False

Because ``value=None`` means "read", writing ``None`` requires
``force_write=True``:

.. code-block:: python

    selector(invoice, 'receiver.email', None)                     # read: None
    selector(invoice, 'receiver.email', None, force_write=True)   # write: True
    invoice   # {'receiver': {'name': 'ACME SpA', 'email': None}}

Errors and ``debug``
--------------------

By default errors are not raised: a failed read returns ``None`` and a
failed write returns ``False``. With ``debug=True`` the exception is raised
instead, which helps to find out why a selector does not work:

.. code-block:: python

    from derafu_selector import NotAssignableError

    try:
        selector({'receiver': 'text'}, 'receiver.name', 'ACME', debug=True)
    except NotAssignableError as error:
        print(error)   # 'str' object does not support key assignment

The library raises these exceptions, all of them subclasses of built-in
exceptions:

=================================================================  ===================  ==========================================================
Exception                                                          Subclass of          Raised when
=================================================================  ===================  ==========================================================
:class:`~derafu_selector.selector.NotADictionaryError`             ``AttributeError``   A key is read from, or created on, a value that is not a
                                                                                        dictionary.
:class:`~derafu_selector.selector.NotAssignableError`              ``TypeError``        A key is assigned on a value that is not a dictionary.
:class:`~derafu_selector.selector.NotIterableError`                ``TypeError``        A list lookup (``list[key=value:result]``) finds a value
                                                                                        that is not a list.
:class:`~derafu_selector.selector.UnsupportedOperatorError`        ``ValueError``       A ternary IF uses an unknown operator. It is handled
                                                                                        internally: the IF returns ``None``.
=================================================================  ===================  ==========================================================

Errors from the JSONPath and JMESPath libraries (for example, an invalid
query) are also raised with ``debug=True``.

``force_write`` and ``debug`` are keyword-only: they must be passed by
name.

Case-insensitive keys
---------------------

:func:`~derafu_selector.selector.dictionary_read_case_insensitive` reads a
key ignoring upper and lower case, which is useful for HTTP headers:

.. code-block:: python

    from derafu_selector import dictionary_read_case_insensitive

    headers = {'Content-Type': 'application/json'}
    dictionary_read_case_insensitive(headers, 'content-type')   # 'application/json'
