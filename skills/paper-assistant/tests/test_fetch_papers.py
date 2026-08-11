import importlib.util
from datetime import date
import pathlib
import tempfile
import unittest


MODULE_PATH = pathlib.Path(__file__).parents[1] / "scripts" / "fetch_papers.py"
SPEC = importlib.util.spec_from_file_location("fetch_papers", MODULE_PATH)
fetch_papers = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fetch_papers)

MARK_MODULE_PATH = pathlib.Path(__file__).parents[1] / "scripts" / "mark_push.py"
MARK_SPEC = importlib.util.spec_from_file_location("mark_push", MARK_MODULE_PATH)
mark_push = importlib.util.module_from_spec(MARK_SPEC)
MARK_SPEC.loader.exec_module(mark_push)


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

    def test_impact_title_requires_explicit_domain_evidence(self):
        generic_domains, _, _ = fetch_papers.classify_paper(
            "A survey of object detection used in autonomous driving and medical imaging",
            title="A Comprehensive Review of YOLO Architectures",
        )
        driving_domains, _, _ = fetch_papers.classify_paper(
            "Trajectory Prediction for Autonomous Driving: Progress and Challenges. "
            "A survey of forecasting methods for traffic participants.",
            title="Trajectory Prediction for Autonomous Driving: Progress and Challenges",
        )
        embodied_domains, _, _ = fetch_papers.classify_paper(
            "Vision-Language-Action Models for Robot Manipulation. "
            "A generalist manipulation policy.",
            title="Vision-Language-Action Models for Robot Manipulation",
        )

        self.assertEqual(
            fetch_papers.classify_impact_title(
                "A Comprehensive Review of YOLO Architectures", generic_domains
            ),
            [],
        )
        self.assertEqual(
            fetch_papers.classify_impact_title(
                "Trajectory Prediction for Autonomous Driving: Progress and Challenges",
                driving_domains,
            ),
            ["autonomous_driving"],
        )
        self.assertEqual(
            fetch_papers.classify_impact_title(
                "Vision-Language-Action Models for Robot Manipulation", embodied_domains
            ),
            ["embodied_ai"],
        )

    def test_institutions_are_unique_and_never_inferred(self):
        authorships = [
            {
                "institutions": [
                    {"display_name": "Example University"},
                    {"display_name": "Example Lab"},
                ]
            },
            {
                "institutions": [
                    {"display_name": "Example University"},
                    {"display_name": ""},
                ]
            },
        ]
        self.assertEqual(
            fetch_papers._institutions_from_authorships(authorships),
            ["Example University", "Example Lab"],
        )
        self.assertEqual(fetch_papers._institutions_from_authorships([]), [])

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
            state = fetch_papers.load_push_state(handle.name)
            self.assertEqual(state["high_impact"], set())

    def test_impact_enrichment_uses_age_normalized_citations(self):
        papers = [
            {
                "id": "arxiv:2601.12345v1",
                "canonical_id": "arxiv:2601.12345",
                "published": "2026-01-01",
                "score": 80,
                "domains": ["embodied_ai"],
            }
        ]
        metrics = {
            "arxiv:2601.12345": {
                "source": "OpenAlex",
                "citation_count": 24,
                "fwci": 3.0,
                "citation_percentile": 0.95,
                "top_1_percent": False,
                "top_10_percent": True,
            }
        }
        enriched = fetch_papers.enrich_impact_metrics(
            papers, metrics, today=date(2026, 8, 11)
        )
        self.assertEqual(len(enriched), 1)
        self.assertEqual(enriched[0]["feed_track"], "high_impact")
        self.assertGreater(enriched[0]["quality_metrics"]["citation_velocity_per_month"], 3)

    def test_dual_feed_has_six_latest_four_impact_and_balanced_domains(self):
        latest = []
        impact = []
        for domain_index, domain in enumerate(("autonomous_driving", "embodied_ai")):
            for index in range(5):
                latest.append(
                    {
                        "id": f"arxiv:2608.{domain_index + 1}{index:04d}v1",
                        "canonical_id": f"arxiv:2608.{domain_index + 1}{index:04d}",
                        "published": "2026-08-10",
                        "score": 100 - index,
                        "domains": [domain],
                    }
                )
            for index in range(3):
                impact.append(
                    {
                        "id": f"arxiv:2603.{domain_index + 1}{index:04d}v1",
                        "canonical_id": f"arxiv:2603.{domain_index + 1}{index:04d}",
                        "published": "2026-03-01",
                        "score": 80 - index,
                        "impact_score": 200 - index,
                        "quality_metrics": {"citation_count": 20 - index},
                        "domains": [domain],
                        "feed_track": "high_impact",
                        "recommendation_type": "高影响回顾",
                        "selection_reason": "test",
                    }
                )
        selected = fetch_papers.select_dual_feed(
            latest,
            impact,
            {"latest": set(), "high_impact": set()},
            limit=10,
        )
        self.assertEqual(len(selected), 10)
        self.assertEqual(sum(p["feed_track"] == "latest" for p in selected), 6)
        self.assertEqual(sum(p["feed_track"] == "high_impact" for p in selected), 4)
        self.assertEqual(
            sum(p["selected_domain"] == "autonomous_driving" for p in selected), 5
        )
        self.assertEqual(sum(p["selected_domain"] == "embodied_ai" for p in selected), 5)

    def test_state_migration_keeps_legacy_only_in_latest_track(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "pushed.json"
            path.write_text('{"pushed":["arxiv:2607.12345v2"]}', encoding="utf-8")
            state = mark_push.load_state(str(path))
            self.assertEqual(state["tracks"]["latest"], ["arxiv:2607.12345"])
            self.assertEqual(state["tracks"]["high_impact"], [])
            mark_push.add_to_track(state, "high_impact", ["arxiv:2607.12345v3"])
            self.assertEqual(state["tracks"]["high_impact"], ["arxiv:2607.12345"])


if __name__ == "__main__":
    unittest.main()
