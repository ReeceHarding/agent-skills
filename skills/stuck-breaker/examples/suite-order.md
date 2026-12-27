# Exercise: a test that fails only after another test

The fictional layout starts as `standard`. A test checks `compact` mode;
another test expects the default. A retry with a longer timeout has not
explained a reported suite failure. The small [script](suite_order.py) uses
only an in-memory setting, no sleeps, external services or real configuration.

## Make predictions first

Keep the affected test and its assertion unchanged. Compare these two
hypotheses under the same conditions:

| Check | Failure intrinsic to the affected test (for example, consistently exceeding its own timeout) | Earlier test changes the setting without restoring it |
| --- | --- | --- |
| Affected test alone | Fails | Passes |
| Affected test first, changing test second | Fails | Both pass |
| Changing test first, affected test second | Fails | Changing test passes; affected test fails |

From the stuck-breaker skill folder, run these three commands in separate
processes. Before looking at the observations below, compare the outcomes
with the predictions.

```sh
python3 examples/suite_order.py alone
python3 examples/suite_order.py affected-first
python3 examples/suite_order.py polluter-first
```

The last command deliberately exits nonzero in the unfixed demonstration.

## Observations

| Order | Observed result | Exit status |
| --- | --- | --- |
| Alone | One test passes | 0 |
| Affected first | Both tests pass | 0 |
| Polluter first | The changing test passes; the affected test fails with `'compact' != 'standard'` | 1 |

The affected test only failed after the other test ran. The failed assertion
shows the changed setting, not a timeout. That discriminates between the
two stated predictions in this miniature. It does not rule out every possible
timing problem in a real suite. Keep the failing case and inspect the
predecessor's state changes instead of increasing the timeout again.

## Smallest fix

Register cleanup before mutating the setting:

```python
self.addCleanup(settings.__setitem__, "layout", settings["layout"])
```

That restores the prior value even if the changing test's assertion fails.
The script's `--fixed` flag turns on just this cleanup. Repeat the same
observations:

```sh
python3 examples/suite_order.py alone --fixed
python3 examples/suite_order.py affected-first --fixed
python3 examples/suite_order.py polluter-first --fixed
```

All three commands now exit 0, with one, two and two tests passing
respectively. The affected assertion still requires `standard`; it was not
weakened. The original demonstration remains reproducible without the flag.
Each run creates a fresh local dictionary and ends without changing the
environment. This optional script lives outside normal test discovery.
