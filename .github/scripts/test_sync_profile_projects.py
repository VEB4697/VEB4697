import unittest

from sync_profile_projects import END_MARKER, START_MARKER, render_projects, update_readme


def project(name, updated_at, **overrides):
    result = {
        "name": name,
        "html_url": f"https://github.com/VEB4697/{name}",
        "description": "",
        "language": None,
        "stargazers_count": 0,
        "updated_at": updated_at,
    }
    result.update(overrides)
    return result


class RenderProjectsTests(unittest.TestCase):
    def test_sorts_filters_limits_and_escapes_source_data(self):
        projects = [
            project(
                "safe_project",
                "2026-12-20T14:00:00Z",
                description="Alert | <img>\nnext",
                language="C++",
                stargazers_count=2,
            ),
            project("veb4697", "2026-12-22T00:00:00Z"),
            project("bad name", "2026-12-23T00:00:00Z"),
        ]
        projects.extend(
            project(f"project-{index}", f"2026-12-{index + 1:02}T00:00:00Z")
            for index in range(1, 8)
        )

        table = render_projects(projects)
        rows = table.splitlines()[2:]

        self.assertEqual(len(rows), 6)
        self.assertIn("[safe\\_project]", rows[0])
        self.assertIn("[project\\-7]", rows[1])
        self.assertNotIn("veb4697", table)
        self.assertNotIn("bad name", table)
        self.assertIn("Alert \\| &lt;img&gt; next", table)
        self.assertIn("C\\+\\+", table)

    def test_updates_only_the_marked_readme_section(self):
        readme = f"before\n{START_MARKER}\nold table\n{END_MARKER}\nafter"

        result = update_readme(readme, "new table")

        self.assertEqual(
            result,
            f"before\n{START_MARKER}\nnew table\n{END_MARKER}\nafter",
        )

    def test_rejects_missing_or_duplicate_markers(self):
        with self.assertRaises(RuntimeError):
            update_readme("no markers", "table")
        with self.assertRaises(RuntimeError):
            update_readme(
                f"{START_MARKER}\n{END_MARKER}\n{START_MARKER}\n{END_MARKER}",
                "table",
            )


if __name__ == "__main__":
    unittest.main()
