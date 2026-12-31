# \# Decision Matrix

#

# \## Project A — Indian Income-Tax Engine

#

# | Component | Chosen Approach | Evidence / Reason | Current Limitation |

# |---|---|---|---|

# | Final tax arithmetic | Rule-based engine | Uses explicit tax rules and Decimal arithmetic | Required deductions and surcharge provisions are not all fully implemented or independently verified |

# | Natural-language extraction | LLM | Gemini parser extracts structured tax-related fields | Clarification for all missing, ambiguous and contradictory inputs is incomplete |

# | Rule updates | LLM-assisted compilation with human validation | Compiler generates structured JSON and validates its structure | Full executable compiled-rule path and complete three-way benchmark are incomplete |

# | Tax-law audit trail | Rule-based | Applied rule identifiers are returned | Complete clause-level traceability is incomplete |

#

# \*\*Testing status:\*\* The combined automated test suite passed 372 tests in the latest local run. This does not replace the assignment requirement of at least 30 official tax-calculator comparisons or prove correctness for every required tax provision.

#

# \## Project B — NYC 311 Data-Quality Detection

#

# | Component | Chosen Approach | Measured Evidence | Limitation |

# |---|---|---|---|

# | Required-column rename detection | Schema rules | Detected the missing `agency\_name` column in the revised schema corruption | Tested on one controlled schema corruption; clean-batch false-alarm rate is not measured |

# | 11 row-level corruption categories | Rule-based detector | Macro F1 = 1.0000 on the controlled injected batch | Rules directly target injected patterns; generalization to unseen corruption is unproven |

# | Generic anomaly detection | Isolation Forest | Precision = 0.0494, Recall = 0.0582, F1 = 0.0534 | Poor detection quality on the heterogeneous synthetic batch |

# | LLM review | Gemini LLM | Preliminary 21-row sample: Precision = 1.0000, Recall = 0.5455, F1 = 0.7059 | Small sample; not a full-dataset evaluation; token usage and API cost unavailable |

# | Hybrid pipeline | Rules + ML + Gemini | Precision = 0.4717, Recall = 1.0000, F1 = 0.6410; 1,232 false positives | OR-based combination; rule detector already catches all injected corruptions, so independent Gemini improvement is not established |

#

# \## Overall Recommendation

#

# 1\. Use deterministic rules for tax arithmetic, but only after implementing and independently validating all required tax provisions.

# 2\. Use an LLM for natural-language understanding and selective investigation, not as the authority for financial calculations.

# 3\. Use schema and row-level rules as the first layer of data-quality detection.

# 4\. Use ML and LLM outputs as secondary signals only when their additional value is demonstrated through measurements.

# 5\. Keep limitations visible and avoid comparing experiments that use different datasets or corruption designs as though they were directly comparable.

#

# \## Remaining Validation Work

#

# \- Complete the required official tax-calculator comparisons for Project A.

# \- Validate the remaining tax provisions and benchmark all three approaches.

# \- Evaluate LLM detection on a larger revised Project B sample.

# \- Measure clean-batch false alarms, throughput and processing cost.

# \- Test the hybrid pipeline on independent data to establish whether it improves detection quality.

