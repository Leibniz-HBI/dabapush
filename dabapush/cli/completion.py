"""Complete reader and writer configuration keys for Click."""

import inspect
from pathlib import Path

import click
import yaml

from dabapush.Configuration import Registry


def _configured_class(kind: str, name: str) -> type | None:
    # Click skips command callbacks during completion. Look up only the YAML
    # tag, without constructing the project or its plugin instances.
    try:
        with Path("dabapush.yml").open(encoding="utf8") as config:
            node = yaml.compose(config, Loader=yaml.SafeLoader)
    except (OSError, UnicodeError, yaml.YAMLError):
        return None

    for key in (f"{kind}s", name):
        if not isinstance(node, yaml.MappingNode):
            return None
        node = next((value for field, value in node.value if field.value == key), None)

    if not isinstance(node, yaml.MappingNode):
        return None
    plugins = Registry.readers() if kind == "reader" else Registry.writers()
    for plugin in plugins:
        config_class = plugin.load()
        if config_class.yaml_tag == node.tag:
            return config_class
    return None


def shell_complete(
    ctx: click.Context, param: click.Parameter, incomplete: str, *, kind: str
) -> list[str]:
    """Suggest unused key= arguments for the selected plugin."""
    if "=" in incomplete:
        return []

    # With an unfinished -p, Click can leave positional arguments unparsed.
    adding = "type" in ctx.params
    target = ctx.params.get("type" if adding else "name")
    if not target and ctx.args:
        target = ctx.args[0]
    if not target:
        return []

    if adding:
        getter = Registry.get_reader if kind == "reader" else Registry.get_writer
        config_class = getter(target)
    else:
        config_class = _configured_class(kind, target)

    if config_class is None:
        return []

    used = {value.partition("=")[0] for value in ctx.params.get(param.name, ())}
    return [
        f"{key}="
        for key, arg in inspect.signature(config_class).parameters.items()
        if arg.kind in (arg.POSITIONAL_OR_KEYWORD, arg.KEYWORD_ONLY)
        and not key.startswith("_")
        and key not in {"name", "id"}
        and key not in used
        and key.startswith(incomplete)
    ]
