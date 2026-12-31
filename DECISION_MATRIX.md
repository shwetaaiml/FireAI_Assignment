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

# | LLM review | LLM | Earlier experiment used 30 sampled rows on a previous corruption design | Not comparable to the revised experiment; fresh evaluation is pending |

# | Hybrid pipeline | Rules + ML + LLM | Earlier experiment exists for the previous corruption design | Must be rerun on the revised batch before drawing conclusions |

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

# \- Rerun the LLM detector on the revised Project B corruption batch.

# \- Rerun and evaluate the hybrid pipeline.

# \- Measure clean-batch false alarms, throughput and processing cost.



