"""Offline regressions for option isolation and DataFrame conversion errors."""

import unittest
from unittest.mock import patch

from apisync import create_pull
from apisync.engines.engines import MultiRestEngine
from apisync.outputs.outputs import ListOutput
from apisync.parsers.parsers import DummyParser, PandasParser


class OptionIsolationTests(unittest.TestCase):
    def test_default_request_options_are_not_shared(self):
        output = ListOutput(DummyParser(), "json")
        first = MultiRestEngine([], output)
        second = MultiRestEngine([], output)
        first.request_kwargs["timeout"] = 5
        self.assertEqual(second.request_kwargs, {})

    def test_default_search_paths_are_not_shared(self):
        first = ListOutput(DummyParser(), "json")
        second = ListOutput(DummyParser(), "json")
        first.json_searchpath.append("rows")
        self.assertEqual(second.process_data({"id": 1}), {"id": 1})

    def test_factory_accepts_none_for_optional_output_and_parser_options(self):
        pull = create_pull("multi_rest", "list", "dummy", "json",
                           engine_kwargs={"url_list": []}, output_kwargs=None, parser_kwargs=None)
        pull.output.set_data({"id": 1})
        self.assertEqual(pull.show(), [{"id": 1}])

    def test_explicit_options_and_search_path_still_work(self):
        pull = create_pull("multi_rest", "list", "dummy", "json",
                           engine_kwargs={"url_list": [], "request_kwargs": {"ssl": False}},
                           output_kwargs={"json_searchpath": ["rows"]})
        self.assertEqual(pull.request_kwargs, {"ssl": False})
        pull.output.set_data({"rows": [{"id": 1}]})
        self.assertEqual(pull.show(), [{"id": 1}])


class DataFrameErrorTests(unittest.TestCase):
    def test_invalid_records_keep_the_conversion_error_as_cause(self):
        for error in (ValueError("bad shape"), TypeError("bad type")):
            with self.subTest(error=type(error).__name__):
                with patch("apisync.parsers.parsers.pd.DataFrame", side_effect=error):
                    with self.assertRaisesRegex(ValueError, "Cannot convert to a dataframe") as caught:
                        PandasParser().parse(object())
                self.assertIs(caught.exception.__cause__, error)

    def test_process_control_exceptions_are_not_swallowed(self):
        for error in (KeyboardInterrupt(), SystemExit(2)):
            with self.subTest(error=type(error).__name__):
                with patch("apisync.parsers.parsers.pd.DataFrame", side_effect=error):
                    with self.assertRaises(type(error)):
                        PandasParser().parse([])

    def test_valid_records_still_become_dataframe(self):
        result = PandasParser().parse([{"id": 1}, {"id": 2}])
        self.assertEqual(result.to_dict("records"), [{"id": 1}, {"id": 2}])


if __name__ == "__main__":
    unittest.main()
