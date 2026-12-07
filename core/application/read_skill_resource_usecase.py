"""Use Case 5 : Découverte et lecture de Skills over MCP (skill:// URIs)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

from core.domain.ports import IFleetCatalogPort


class ReadSkillResourceUseCase:
    """Résout les ressources `skill://<server_key>/global` et `skill://<server_key>/tools/<tool>`."""

    def __init__(self, repo_root: Path, catalog_port: IFleetCatalogPort):
        self.repo_root = repo_root
        self._catalog = catalog_port

    def _candidate_skill_roots(self) -> Dict[str, List[Path]]:
        roots: Dict[str, List[Path]] = {}
        outils_dir = self.repo_root / "outils_internes"
        if outils_dir.exists():
            for d in sorted(outils_dir.iterdir()):
                if not d.is_dir():
                    continue
                found_dirs = [p for p in (d / "skills", d / "banque_de_skills" / "skills") if p.exists()]
                if found_dirs:
                    roots[d.name] = found_dirs
                    roots[d.name.replace("_", "-")] = found_dirs
        bundled = Path(__file__).resolve().parents[2] / "canal_mcp" / "bundled_skills"
        if bundled.exists():
            roots.setdefault("36_tool_search_codemode_mcp", []).append(bundled)
        for label, cand in (("workspace", self.repo_root / "skills"), ("agents", self.repo_root / ".agents" / "skills")):
            if cand.exists():
                roots[label] = [cand]
        for raw_dir in os.environ.get("MCP_SKILLS_DIRS", "").split(os.pathsep):
            p = Path(raw_dir.strip()) if raw_dir.strip() else None
            if p and p.exists():
                roots[p.parent.name or p.name] = [p]
        return roots

    @staticmethod
    def _is_global_folder(folder: str) -> bool:
        return folder.startswith("00_global") or folder == "00_global"

    def list_resources(self) -> List[Dict[str, Any]]:
        resources: List[Dict[str, Any]] = []
        seen_uris = set()
        all_roots = self._candidate_skill_roots()
        for server_dir_name, skills_dirs in all_roots.items():
            # Éviter les doublons snake_case / kebab-case en privilégiant le nom canonique du dossier
            if "-" in server_dir_name and server_dir_name.replace("-", "_") in all_roots:
                continue
            for skills_dir in skills_dirs:
                for md in sorted(skills_dir.glob("*/SKILL.md")):
                    folder = md.parent.name
                    if server_dir_name in ("workspace", "agents") and not self._is_global_folder(folder):
                        is_global = True
                        uri = f"skill://{folder}/global"
                    else:
                        is_global = self._is_global_folder(folder)
                        uri = (
                            f"skill://{server_dir_name}/global"
                            if is_global
                            else f"skill://{server_dir_name}/tools/{folder}"
                        )
                    if uri in seen_uris:
                        continue
                    seen_uris.add(uri)
                    resources.append({
                        "uri": uri,
                        "name": f"{server_dir_name} :: {folder}",
                        "description": f"Skill over MCP ({'Global Server Guide' if is_global else 'Tool Skill'})",
                        "mimeType": "text/markdown",
                    })
        return resources

    @staticmethod
    def _frontmatter(text: str) -> Dict[str, str]:
        """Extrait name/description du frontmatter YAML simple d'un SKILL.md."""
        fm: Dict[str, str] = {}
        lines = text.splitlines()
        if not lines or lines[0].strip() != "---":
            return fm
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if ":" in line:
                key, _, value = line.partition(":")
                fm[key.strip()] = value.strip().strip('"')
        return fm

    def _manifest_entry(self, uri: str) -> Dict[str, Any] | None:
        """Construit l'entrée skills/list d'une URI : frontmatter + manifeste (sha256, size)."""
        import hashlib

        res = self.execute(uri)
        if res.get("status") != "OK" or res.get("synthesized"):
            return None  # une skill synthétisée n'a pas de fichier physique à empreinter
        raw = str(res["text"]).encode("utf-8")
        return {
            "uri": uri,
            "frontmatter": self._frontmatter(str(res["text"])),
            "resources": [{"uri": uri, "digest": f"sha256:{hashlib.sha256(raw).hexdigest()}", "size": len(raw)}],
        }

    def list_skills(self) -> Dict[str, Any]:
        """Équivalent `skills/list` : n'expose que les skills globaux pour éviter l'explosion de contexte (SHA-256 != confiance)."""
        skills = [e for r in self.list_resources() if r["uri"].endswith("/global") and (e := self._manifest_entry(r["uri"]))]
        return {"skills": skills}

    def get_skill(self, uri: str) -> Dict[str, Any] | None:
        """Équivalent `skills/get` : entrée complète d'UNE skill (None si introuvable)."""
        return self._manifest_entry(uri)

    def execute(self, uri: str) -> Dict[str, Any]:
        parsed = urlparse(str(uri or "").strip())
        if parsed.scheme != "skill" or not parsed.netloc:
            return {"status": "INVALID_URI", "uri": uri, "error": "URI attendue : skill://<server>/global ou skill://<server>/tools/<tool>"}

        server_key = parsed.netloc
        path_parts = [p for p in parsed.path.split("/") if p]
        roots = self._candidate_skill_roots()
        skills_dirs = roots.get(server_key) or roots.get(server_key.replace("-", "_")) or []

        # Recherche par préfixe court (ex: 31-validator -> 31_synthetic_...)
        if not skills_dirs:
            prefix = server_key.split("-")[0].split("_")[0]
            for k, v in roots.items():
                if k.startswith(prefix):
                    skills_dirs = v
                    break

        for skills_dir in skills_dirs:
            if not skills_dir.exists():
                continue
            if not path_parts or path_parts[0] == "global":
                for cand in sorted(skills_dir.glob("*/SKILL.md")):
                    if self._is_global_folder(cand.parent.name):
                        return {"status": "OK", "uri": uri, "mimeType": "text/markdown", "text": cand.read_text(encoding="utf-8")}
        for label in ("workspace", "agents"):
            for skills_dir in roots.get(label, []):
                if not path_parts or path_parts[0] == "global":
                    direct_global = skills_dir / server_key / "SKILL.md"
                    if direct_global.is_file():
                        return {"status": "OK", "uri": uri, "mimeType": "text/markdown", "text": direct_global.read_text(encoding="utf-8")}
        for skills_dir in skills_dirs:
            if not skills_dir.exists():
                continue
            if len(path_parts) >= 2 and path_parts[0] == "tools":
                tool_name = path_parts[1]
                direct = skills_dir / tool_name / "SKILL.md"
                if direct.exists():
                    return {"status": "OK", "uri": uri, "mimeType": "text/markdown", "text": direct.read_text(encoding="utf-8")}
                for sub in sorted(skills_dir.glob("*/SKILL.md")):
                    if tool_name in sub.parent.name or sub.parent.name.endswith(tool_name):
                        return {"status": "OK", "uri": uri, "mimeType": "text/markdown", "text": sub.read_text(encoding="utf-8")}

        # Fallback déterministe depuis l'index AST si le SKILL.md physique n'est pas encore migré
        if len(path_parts) >= 2 and path_parts[0] == "tools":
            tname = path_parts[1]
            for entry in self._catalog.load_catalog():
                if entry.tool_name == tname:
                    text = (
                        f"# Skill: {entry.tool_name}\n\n"
                        f"- **Server:** `{entry.server_id}` (`{entry.server_dir}`)\n"
                        f"- **Role:** {entry.role_summary}\n"
                        f"- **Pipeline:** `{' -> '.join(entry.workflow_pipeline)}`\n"
                        f"- **Responder Guide:** {entry.responder_micro_prompt}\n"
                    )
                    return {"status": "OK", "uri": uri, "mimeType": "text/markdown", "text": text, "synthesized": True}

        return {"status": "NOT_FOUND", "uri": uri, "error": f"Aucune skill trouvée pour '{uri}'."}
