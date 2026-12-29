# Compatibility testing

Inherit [repository guidance](../AGENTS.md). Read [state](state.json) and the selected experiment's state and feature design. The application twin consumes [Bootstrap](../bootstrap/) and the skills lab consumes [Reference](../reference/). Keep their dependencies and results independent.

Begin with a frozen control. Compare the direct result, user-visible state, outgoing request and failures on identical inputs. Test whether a known regression is detected. Report only what is observed. Never promote a changed copy of upstream code as a control.
