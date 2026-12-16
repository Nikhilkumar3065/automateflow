from .schemas import require


def get_topological_order(node_ids, edges):
    """Kahn's algorithm waits for all incoming edges, including at joins."""
    outgoing = {key: [] for key in node_ids}
    incoming = dict.fromkeys(outgoing, 0)
    for edge in edges:
        outgoing[edge["source"]].append(edge["target"])
        incoming[edge["target"]] += 1

    ready = [key for key in incoming if incoming[key] == 0]
    order = []
    while ready:
        key = ready.pop(0)
        order.append(key)
        for target in outgoing[key]:
            incoming[target] -= 1
            if incoming[target] == 0:
                ready.append(target)
    require(len(order) == len(incoming), "Workflow contains a cycle.")
    return order
