# SPDX-FileCopyrightText: 2026 RWTH Aachen University, Institute for Man-Machine Interaction (MMI)
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Tests for dedl2arazzo on a small example description.

Run: python -m unittest discover -s arazzo/tests
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import dedl2arazzo as d  # noqa: E402


class ExampleProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        proj = d.Projector(d.load(HERE / "example.jsonld"), {"station_api": "https://api.example.org/openapi.json"})
        cls.doc = proj.document()
        cls.wf = cls.doc["workflows"][0]
        cls.steps = {s["stepId"]: s for s in cls.wf["steps"]}

    def test_document(self):
        self.assertEqual(self.doc["arazzo"], "1.1.0")
        self.assertEqual(len(self.doc["workflows"]), 1)
        self.assertEqual(self.doc["x-dedl-skipped"], ["stub_process: no service task"])

    def test_inputs(self):
        inputs = self.wf["inputs"]
        self.assertEqual(inputs["properties"]["make_public"], {"type": "boolean"})
        self.assertEqual(inputs["required"], ["client_id", "station_city"])

    def test_step_order(self):
        self.assertEqual([s["stepId"] for s in self.wf["steps"]], ["getToken", "createStation", "publishStation"])

    def test_operation_path(self):
        self.assertEqual(self.steps["publishStation"]["operationPath"],
                         "{$sourceDescriptions.stationApi.url}#/paths/~1stations~1%7Bstation_id%7D~1public/put")

    def test_source_descriptions(self):
        sources = {s["name"]: s for s in self.doc["sourceDescriptions"]}
        self.assertEqual(sources["stationApi"]["url"], "https://api.example.org/openapi.json")
        self.assertIn("x-dedl-warnings", sources["idp"])

    def test_body_and_values(self):
        body = self.steps["createStation"]["requestBody"]
        self.assertEqual(body["contentType"], "application/json")
        self.assertEqual(body["payload"], {"label": "Station {$inputs.station_city}",
                                           "location": {"city": "$inputs.station_city"}})
        token = self.steps["getToken"]["requestBody"]["payload"]
        self.assertEqual(token, {"client_id": "$inputs.client_id", "grant_type": "client_credentials"})

    def test_parameters(self):
        params = {p["name"]: p for p in self.steps["publishStation"]["parameters"]}
        self.assertEqual(params["Authorization"], {"name": "Authorization", "in": "header",
                                                   "value": "Bearer {$steps.getToken.outputs.access_token}"})
        self.assertEqual(params["station_id"]["in"], "path")
        self.assertEqual(params["station_id"]["value"], "$steps.createStation.outputs.station_id")

    def test_outputs_and_success(self):
        self.assertEqual(self.steps["getToken"]["outputs"], {"access_token": "$response.body#/access_token"})
        self.assertEqual(self.steps["getToken"]["successCriteria"], [{"condition": "$statusCode == 200"}])
        self.assertEqual(self.wf["outputs"], {"station_id": "$steps.createStation.outputs.station_id"})

    def test_gateway(self):
        actions = self.steps["createStation"]["onSuccess"]
        self.assertEqual(actions[0]["type"], "goto")
        self.assertEqual(actions[0]["stepId"], "publishStation")
        self.assertEqual(actions[0]["criteria"], [{"condition": "$inputs.make_public == true"}])
        self.assertEqual(actions[1]["type"], "end")
        self.assertNotIn("criteria", actions[1])

    def test_warnings(self):
        warnings = " ".join(self.wf["x-dedl-warnings"])
        self.assertIn("Base64Url", warnings)
        self.assertIn("Bearer", warnings)
        self.assertIn("alternative output sets", warnings)


class PayloadBuilder(unittest.TestCase):
    def test_arrays_and_replacements(self):
        payload, repl = d.build_payload([
            (["policy"], "$inputs.offer"),
            (["policy", "assigner"], "$inputs.assigner"),
            (["ids", 1, "value"], "b"),
            (["ids", 0, "value"], "a"),
        ])
        self.assertEqual(payload, {"policy": "$inputs.offer", "ids": [{"value": "a"}, {"value": "b"}]})
        self.assertEqual(repl, [{"target": "/policy/assigner", "value": "$inputs.assigner"}])

    def test_whole_body(self):
        payload, repl = d.build_payload([([], "$inputs.document")])
        self.assertEqual(payload, "$inputs.document")
        self.assertEqual(repl, [])


if __name__ == "__main__":
    unittest.main()
