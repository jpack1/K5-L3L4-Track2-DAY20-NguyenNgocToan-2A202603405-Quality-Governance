package orders_authz

import rego.v1

default allow := false
default reason := "UNKNOWN_PRINCIPAL"

known(principal, request) if {
    is_object(principal)
    is_object(request)
    id := object.get(principal, "principal_id", null)
    id != null
    id == object.get(request, "principal_id", null)
}

same_region(principal, request) if {
    trusted := object.get(principal, "region", null)
    trusted in {"NORTH", "CENTRAL", "SOUTH"}
    trusted == object.get(request, "region", null)
}

reason := "UNKNOWN_PRINCIPAL" if not known(object.get(input, "principal", null), object.get(input, "request", null))
else := "ROLE_DENIED" if object.get(input.principal, "role", null) != "agent"
else := "ACTION_DENIED" if object.get(input.request, "action", null) != "read"
else := "RESOURCE_DENIED" if object.get(input.request, "resource", null) != "orders_agent"
else := "REGION_DENIED" if not same_region(input.principal, input.request)
else := "ALLOW_REGION"

allow := reason == "ALLOW_REGION"

region := input.principal.region if allow
