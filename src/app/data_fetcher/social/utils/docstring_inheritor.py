def inherit_doc(parent_class):
    """
    Inherit parent method docstring.
    If child has its own docstring, append it below the parent's.
    """
    def decorator(func):
        parent = getattr(parent_class, func.__name__, None)
        if not parent:
            return func

        parent_doc = parent.__doc__ or ""
        child_doc = func.__doc__ or ""

        if child_doc.strip():
            # Child has its own docstring → merge
            func.__doc__ = f"{parent_doc}\n\n{child_doc}"
        else:
            # Child has no docstring → fully inherit parent
            func.__doc__ = parent_doc

        return func
    return decorator
