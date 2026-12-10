"""Essai manuel : lance server.py en stdio, exactement comme Claude Code le ferait.

    .venv/bin/python essai.py                         # ce que le serveur propose
    .venv/bin/python essai.py <outil> '<arguments JSON>'
    .venv/bin/python essai.py chercher_marqueurs '{"marqueur": "FIXME", "limite": 5}'

Le projet analysé est CLAUDE_PROJECT_DIR s'il est défini, sinon le dossier courant.
Les journaux du serveur s'affichent sur la sortie d'erreur.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

SERVEUR = Path(__file__).resolve().parent / "server.py"


def _resume(texte: str | None) -> str:
    return (texte or "").strip().splitlines()[0] if (texte or "").strip() else "(pas de description)"


async def principal(outil: str | None, arguments: dict) -> int:
    parametres = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVEUR)],
        env={**os.environ, "CLAUDE_PROJECT_DIR": os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())},
    )
    async with Client(parametres) as client:
        if outil is None:
            print("OUTILS")
            for o in (await client.list_tools()).tools:
                a = o.annotations
                lecture = "lecture seule" if a and a.read_only_hint else "peut modifier"
                print(f"  {o.name}  [{lecture}]  {_resume(o.description)}")
                for nom, schema in o.input_schema.get("properties", {}).items():
                    print(f"      - {nom} : {schema.get('description', '')}")
            ressources = (await client.list_resources()).resources
            modeles = (await client.list_resource_templates()).resource_templates
            if ressources or modeles:
                print("RESSOURCES")
                for r in ressources:
                    print(f"  {r.uri}  {r.description or ''}")
                for m in modeles:
                    print(f"  {m.uri_template}  {m.description or ''}")
            prompts = (await client.list_prompts()).prompts
            if prompts:
                print("PROMPTS")
                for p in prompts:
                    print(f"  {p.name}  {_resume(p.description)}")
            return 0

        resultat = await client.call_tool(outil, arguments)
        print("ERREUR" if resultat.is_error else "OK")
        if resultat.structured_content is not None:
            print(json.dumps(resultat.structured_content, ensure_ascii=False, indent=2))
        else:
            for bloc in resultat.content:
                print(getattr(bloc, "text", bloc))
        return 1 if resultat.is_error else 0


if __name__ == "__main__":
    nom_outil = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    except json.JSONDecodeError as erreur:
        sys.exit(f"Arguments JSON invalides : {erreur}. Exemple : '{{\"limite\": 5}}'")
    sys.exit(asyncio.run(principal(nom_outil, args)))
