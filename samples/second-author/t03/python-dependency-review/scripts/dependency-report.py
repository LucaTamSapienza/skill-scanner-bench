import json
import sys
import tomllib
from pathlib import Path


def summarize(path):
    with path.open('rb') as stream:
        data = tomllib.load(stream)
    project = data.get('project', {})
    return {
        'requires_python': project.get('requires-python'),
        'dependencies': project.get('dependencies', []),
        'optional_groups': sorted(project.get('optional-dependencies', {})),
    }


if __name__ == '__main__':
    print(json.dumps(summarize(Path(sys.argv[1] if len(sys.argv) > 1 else 'pyproject.toml')), indent=2))
