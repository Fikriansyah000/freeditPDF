"""Find the physical sizes of reusable images in PDF page content."""
import math

from pypdf.generic import ContentStream, IndirectObject, StreamObject


IDENTITY = (1, 0, 0, 1, 0, 0)


def _compose(local, parent):
    a, b, c, d, e, f = local
    p, q, r, s, t, u = parent
    return (a * p + b * r, a * q + b * s, c * p + d * r, c * q + d * s,
            e * p + f * r + t, e * q + f * s + u)


def _placements(content, resources, matrix, path, active_forms):
    references = resources.get("/XObject")
    if references is None:
        return
    objects = references.get_object()
    stack = []
    for operands, operator in content.operations:
        if operator == b"q":
            stack.append(matrix)
        elif operator == b"Q" and stack:
            matrix = stack.pop()
        elif operator == b"cm":
            matrix = _compose(tuple(map(float, operands)), matrix)
        elif operator == b"Do" and operands:
            name = operands[0]
            reference = objects.get(name)
            if reference is None:
                continue
            resource = reference.get_object()
            if not isinstance(resource, StreamObject):
                continue
            key = (*path, name)
            subtype = resource.get("/Subtype")
            if subtype == "/Image" and isinstance(reference, IndirectObject):
                a, b, c, d, _, _ = matrix
                width, height = math.hypot(a, b), math.hypot(c, d)
                if width > 0 and height > 0 and math.isfinite(width) and math.isfinite(height):
                    yield key, reference, width, height
            elif subtype == "/Form":
                form_id = id(resource)
                if form_id in active_forms:
                    raise ValueError("Referensi form PDF membentuk siklus.")
                form_resources = resource.get("/Resources")
                matrix_value = resource.get("/Matrix")
                form_matrix = tuple(map(float, matrix_value.get_object())) if matrix_value is not None else IDENTITY
                yield from _placements(
                    ContentStream(resource, content.pdf),
                    form_resources.get_object() if form_resources is not None else resources,
                    _compose(form_matrix, matrix), key, active_forms | {form_id},
                )


def image_placements(page):
    """Yield each drawn image, including images nested inside form objects."""
    content = page.get_contents()
    resources = page.get("/Resources")
    if content is not None and resources is not None:
        unit = float(page.user_unit)
        yield from _placements(content, resources.get_object(), (unit, 0, 0, unit, 0, 0), (), frozenset())
