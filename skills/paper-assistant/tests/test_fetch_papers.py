import importlib.util
import pathlib
import tempfile
import unittest


MODULE_PATH = pathlib.Path(__file__).parents[1] / "scripts" / "fetch_papers.py"
SPEC = importlib.util.spec_from_file_location("fetch_papers", MODULE_PATH)
fetch_papers = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fetch_papers)


class PaperAssistantTests(unittest.TestCase):
    def test_generic_method_paper_is_not_a_domain_match(self):
        domains, score, tags = fetch_papers.classify_paper(
            "A diffusion world model optimized with reinforcement learning for video games"
        )
        self.assertEqual(domains, [])
        self.assertEqual(score, 0)
        self.assertEqual(tags, [])

    def test_embodied_and_driving_domain_anchors(self):
        embodied, _, _ = fetch_papers.classify_paper(
            "Vision-Language-Action policy for dexterous robot manipulation"
        )
        driving, _, _ = fetch_papers.classify_paper(
            "End-to-end autonomous driving with occupancy prediction"
        )
        self.assertIn("embodied_ai", embodied)
        self.assertIn("autonomous_driving", driving)

    def test_medical_robot_hardware_is_not_embodied_ai(self):
        domains, _, _ = fetch_papers.classify_paper(
            "A pressure-driven catheter enables robotic navigation while avoiding neural injury.",
            title="Eversion-based robots for endoscopic imaging",
        )
        self.assertNotIn("embodied_ai", domains)

    def test_human_driver_study_is_not_autonomous_driving(self):
        domains, _, _ = fetch_papers.classify_paper(
            "82 participants completed a driving simulator study with eye movement data. "
            "The findings may inform autonomous driving algorithms.",
            title="How defensive driving enhances driving safety",
        )
        self.assertNotIn("autonomous_driving", domains)

    def test_generic_planner_listing_driving_as_application_is_excluded(self):
        domains, _, _ = fetch_papers.classify_paper(
            "A general stochastic planner for many environments is applicable to autonomous driving.",
            title="Stochastic Multi-Objective Planning",
        )
        self.assertNotIn("autonomous_driving", domains)

    def test_balanced_selection_and_backfill(self):
        papers = []
        for index in range(7):
            papers.append(
                {
                    "id": f"arxiv:2607.{10000 + index}v1",
                    "canonical_id": f"arxiv:2607.{10000 + index}",
                    "published": "2026-07-22",
                    "score": 50 - index,
                    "domains": ["autonomous_driving"],
                }
            )
        for index in range(3):
            papers.append(
                {
                    "id": f"arxiv:2607.{20000 + index}v1",
                    "canonical_id": f"arxiv:2607.{20000 + index}",
                    "published": "2026-07-22",
                    "score": 60 - index,
                    "domains": ["embodied_ai"],
                }
            )
        selected = fetch_papers.select_balanced(papers, 10)
        self.assertEqual(len(selected), 10)
        self.assertEqual(sum(p["selected_domain"] == "embodied_ai" for p in selected), 3)

    def test_pushed_versions_are_canonicalized(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json") as handle:
            handle.write('{"pushed":["arxiv:2607.12345v1"]}')
            handle.flush()
            self.assertIn("arxiv:2607.12345", fetch_papers.load_pushed(handle.name))


if __name__ == "__main__":
    unittest.main()
