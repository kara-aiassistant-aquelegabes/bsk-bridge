# tests

<!-- agents-index:begin -->
## Index

### `accounts.test.mjs`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `fixture` | 11-15 | `yaml` | Write a registry fixture and return its path. |

### `carryover_check.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `main` | 18-46 | none | Run the suite against the sabotaged installer. |

### `chrome_status.test.mjs`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `connectedFrom` | 26-28 | `statusStdout` | The exact expression chrome.mjs uses to count connected browsers. |

### `env_example_check.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_copy_source` | 30-35 | `work: Path` | Copy the files the guard needs into the temporary tree. |
| `run_guard` | 38-47 | `work: Path` | Run the example guard inside one temporary tree. |
| `main` | 50-77 | none | Run every probe and report any that survived. |

### `fake-bridge.mjs`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `startFakeBridge` | 6-32 | `handlers = {}` | Start a local fake bridge and return its URL and recorded calls. |

### `mutation_check.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_copy_repo` | 77-85 | `work: Path` | Copy the source and fixtures the suite reads into one tree. |
| `run_suite` | 88-114 | `target: str \| None = None, source: str \| None = None` | Run the suite in a fresh copy, optionally with a mutation. |
| `main` | 117-144 | none | Run the baseline and every mutation, reporting survivors. |

### `openaccount.test.mjs`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `sessionsOpen` | 42-45 | none | Read the recorded session open calls from the fake bridge log. |
| `inspect` | 70-76 | `url` | Return the service entry used by URL-based tests. |

### `test_allowlist_basic.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `BasicAllowlistTest.test_unknown_command_is_refused` | 12-16 | `self` | Reject a command outside the allowlist. |
| `BasicAllowlistTest.test_open_requires_url` | 18-22 | `self` | Refuse open without a URL. |
| `BasicAllowlistTest.test_open_builds_the_expected_argv` | 24-46 | `self` | Build the open argv with every option in order. |
| `BasicAllowlistTest.test_open_without_scope_puts_url_first` | 48-51 | `self` | Start the argv with open when no scope is given. |
| `BasicAllowlistTest.test_navigate_passes_context_and_observation` | 53-62 | `self` | Forward context and observation to navigate. |
| `BasicAllowlistTest.test_close_session_requires_session_id` | 64-71 | `self` | Require a session id for close session. |
| `BasicAllowlistTest.test_logs_caps_the_line_count` | 73-76 | `self` | Cap the requested log lines at 200. |
| `BasicAllowlistTest.test_logs_rejects_a_non_numeric_count` | 78-81 | `self` | Raise ValueError for a non-numeric line count. |
| `BasicAllowlistTest.test_click_requires_selector` | 83-86 | `self` | Refuse click without a selector or ref. |
| `BasicAllowlistTest.test_fill_requires_a_value_even_when_empty` | 88-98 | `self` | Require the value key but accept an empty string. |
| `BasicAllowlistTest.test_no_command_accepts_a_shell_metacharacter_as_a_command` | 100-104 | `self` | Refuse a command name that carries shell punctuation. |
| `BasicAllowlistTest.test_open_can_ask_for_the_json_envelope` | 106-109 | `self` | Pass --json and --compact through open. |
| `BasicAllowlistTest.test_open_forwards_session_id_after_the_other_flags` | 111-142 | `self` | Forward --session after the open flags and before JSON. |
| `BasicAllowlistTest.test_open_without_session_id_keeps_the_argv_unchanged` | 144-153 | `self` | Keep the open argv identical when no sessionId is given. |
| `BasicAllowlistTest.test_open_refuses_about_blank` | 155-163 | `self` | Refuse about:blank and point callers at session start. |
| `BasicAllowlistTest.test_session_start_defaults_to_json_only` | 165-170 | `self` | Keep the session start argv minimal without options. |
| `BasicAllowlistTest.test_session_start_forwards_browser_scope_incognito_and_no_focus` | 172-196 | `self` | Forward the session start options in bsk order. |
| `BasicAllowlistTest.test_session_start_omits_false_flags_and_refuses_flag_values` | 198-210 | `self` | Omit false booleans and refuse flag-shaped options. |
| `BasicAllowlistTest.test_sync_can_ask_for_a_compact_delta` | 212-218 | `self` | Pass --json and --compact through sync. |
| `BasicAllowlistTest.test_read_builds_the_expected_argv` | 220-241 | `self` | Forward structured fields as compact JSON. |
| `BasicAllowlistTest.test_read_accepts_fields_as_json_text` | 243-253 | `self` | Accept fields already encoded as JSON text. |
| `BasicAllowlistTest.test_read_refuses_malformed_fields_json` | 255-258 | `self` | Reject malformed fields JSON before child startup. |
| `BasicAllowlistTest.test_read_refuses_a_selector_and_a_ref_together` | 260-266 | `self` | Refuse read when both selector and ref are given. |
| `BasicAllowlistTest.test_read_requires_a_session` | 268-271 | `self` | Require a session for read. |
| `BasicAllowlistTest.test_a_value_that_looks_like_a_flag_is_refused` | 273-285 | `self` | Refuse flag-shaped values in positional-looking fields. |
| `BasicAllowlistTest.test_a_session_id_must_not_look_like_a_flag` | 287-291 | `self` | Refuse a session id outside the strict pattern. |

### `test_allowlist_extract_debug.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `ExtractDebugAllowlistTest.test_extract_table_requires_exactly_one_target` | 12-37 | `self` | Require one of selector or target for extract table. |
| `ExtractDebugAllowlistTest.test_extract_table_refuses_csv_because_it_writes_on_the_host` | 39-46 | `self` | Refuse the CSV form that writes on the browser host. |
| `ExtractDebugAllowlistTest.test_extract_discover_takes_only_a_session` | 48-53 | `self` | Build extract discover with the session id. |
| `ExtractDebugAllowlistTest.test_debug_start_requires_a_name` | 55-65 | `self` | Require a name for debug start. |
| `ExtractDebugAllowlistTest.test_debug_request_defaults_to_the_response_body` | 67-83 | `self` | Default the debug request part to response. |
| `ExtractDebugAllowlistTest.test_debug_request_carries_a_json_pointer` | 85-96 | `self` | Forward a JSON pointer to debug request. |
| `ExtractDebugAllowlistTest.test_debug_request_rejects_an_unknown_part` | 98-104 | `self` | Reject a debug request part outside the allowlist. |
| `ExtractDebugAllowlistTest.test_debug_requests_filters_are_optional` | 106-114 | `self` | Forward the optional URL filter to debug requests. |
| `ExtractDebugAllowlistTest.test_debug_requests_passes_native_filters` | 116-168 | `self` | Forward every native filter and bound to debug requests. |
| `ExtractDebugAllowlistTest.test_debug_request_adds_metadata_and_slice_bounds` | 170-215 | `self` | Forward part, maxChars and offset to debug request. |

### `test_allowlist_interactions.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `InteractionAllowlistTest.test_click_accepts_a_reference_instead_of_a_selector` | 12-21 | `self` | Accept a VOM reference for click. |
| `InteractionAllowlistTest.test_click_requires_exactly_one_target` | 23-33 | `self` | Refuse click with both targets or an invalid ref. |
| `InteractionAllowlistTest.test_fill_accepts_a_reference` | 35-43 | `self` | Accept a VOM reference for fill. |
| `InteractionAllowlistTest.test_click_and_fill_forward_context_expectations_and_json` | 45-96 | `self` | Forward context, expect and json for click and fill. |
| `InteractionAllowlistTest.test_read_accepts_bounds_and_context` | 98-127 | `self` | Forward maxNodes, timeoutMs and context to read. |
| `InteractionAllowlistTest.test_dialog_commands_build_the_expected_argv` | 129-164 | `self` | Build dialog status, accept and dismiss commands. |
| `InteractionAllowlistTest.test_operation_commands_build_the_expected_argv` | 166-211 | `self` | Build operation await and cancel commands. |
| `InteractionAllowlistTest.test_dialog_and_operation_ids_are_validated` | 213-229 | `self` | Refuse malformed dialog, operation and text values. |
| `InteractionAllowlistTest.test_json_can_be_requested_on_listing_commands` | 231-253 | `self` | Pass --json to listing commands when requested. |
| `InteractionAllowlistTest.test_close_accepts_a_scope_but_not_both_identifiers` | 255-268 | `self` | Accept one close target and refuse both. |
| `InteractionAllowlistTest.test_session_stop_validates_the_session` | 270-277 | `self` | Validate the session id for session stop. |
| `InteractionAllowlistTest.test_open_and_navigate_refuse_flag_shaped_values` | 279-292 | `self` | Refuse flag-shaped URL, scope and context values. |

### `test_allowlist_press.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `client_commands` | 13-19 | none | Read the command names from the client allowlist. |
| `PressAllowlistTest.test_press_with_a_reference_builds_the_expected_argv` | 25-40 | `self` | Put the key first and target with a VOM reference. |
| `PressAllowlistTest.test_press_with_a_selector_builds_the_expected_argv` | 42-50 | `self` | Target press with a CSS selector. |
| `PressAllowlistTest.test_press_without_a_target_builds_the_expected_argv` | 52-57 | `self` | Allow an untargeted key for the active page. |
| `PressAllowlistTest.test_press_forwards_popup_tracking_and_observation` | 59-80 | `self` | Forward the popup flag and observation in bsk order. |
| `PressAllowlistTest.test_press_omits_false_popup_tracking` | 82-94 | `self` | Leave the popup flag out when it is false or absent. |
| `PressAllowlistTest.test_press_forwards_action_options` | 96-125 | `self` | Forward context, expectation and json to press. |
| `PressAllowlistTest.test_press_requires_a_key_and_a_session` | 127-137 | `self` | Refuse press without a key, a session or a valid session. |
| `PressAllowlistTest.test_press_refuses_flag_shaped_key_and_options` | 139-148 | `self` | Refuse flag-shaped key, selector or observation. |
| `PressAllowlistTest.test_press_refuses_nul_and_an_overlong_key` | 150-155 | `self` | Refuse a NUL byte or an overlong key name. |
| `PressAllowlistTest.test_press_refuses_an_invalid_ref_or_both_targets` | 157-171 | `self` | Refuse a malformed ref or both targets together. |
| `PressAllowlistTest.test_press_forwards_tab_id_after_the_session` | 173-182 | `self` | Pass --tab-id after --session to target one task tab. |
| `FillNoClearTest.test_fill_forwards_no_clear_when_truthy` | 188-234 | `self` | Append --no-clear before the action options. |
| `FillNoClearTest.test_fill_leaves_no_clear_out_when_absent_or_false` | 236-265 | `self` | Keep the replace behavior when noClear is absent or false. |
| `ClientAllowlistTest.test_press_is_in_the_proxy_allowlist` | 271-273 | `self` | Expose press in the Python command registry. |
| `ClientAllowlistTest.test_client_and_proxy_allowlists_are_equal` | 275-280 | `self` | Keep the client list equal to the proxy registry. |

### `test_allowlist_tab_targeting.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `TabTargetingAllowlistTest.test_tab_targeted_commands_is_exactly_the_expected_set` | 248-271 | `self` | Pin the 15 commands that forward --tab-id. |
| `TabTargetingAllowlistTest.test_each_targeted_command_forwards_a_numeric_tab_id` | 273-278 | `self` | Insert --tab-id after --session for each command. |
| `TabTargetingAllowlistTest.test_each_targeted_command_accepts_a_string_tab_id` | 280-285 | `self` | Accept a numeric string tabId and pass the same argv. |
| `TabTargetingAllowlistTest.test_each_targeted_command_is_unchanged_without_a_tab_id` | 287-295 | `self` | Keep the argv identical without a tabId. |
| `TabTargetingAllowlistTest.test_tab_id_validation_rejects_bad_values` | 297-305 | `self` | Refuse a tabId that is not a positive 64-bit integer. |
| `TabTargetingAllowlistTest.test_tab_id_requires_a_session` | 307-317 | `self` | Refuse tabId without a sessionId on every command. |
| `TabTargetingAllowlistTest.test_commands_without_tab_targeting_ignore_tab_id` | 319-353 | `self` | Never forward --tab-id for commands outside the set. |
| `TabTargetingAllowlistTest.test_validation_helpers_handle_absent_and_present_tab_ids` | 355-369 | `self` | Treat missing or empty tabId as absent in the helpers. |

### `test_allowlist_tabs.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `TabAllowlistTest.test_tab_borrow_builds_the_expected_argv` | 12-41 | `self` | Build tab borrow with a JSON reply. |
| `TabAllowlistTest.test_tab_borrow_accepts_a_bounded_timeout` | 43-73 | `self` | Forward a confirmation timeout inside the allowed range. |
| `TabAllowlistTest.test_tab_borrow_validates_the_tab_id` | 75-83 | `self` | Refuse a tab id that is not a positive 64-bit integer. |
| `TabAllowlistTest.test_tab_borrow_requires_a_session` | 85-90 | `self` | Require a valid session id for tab borrow. |
| `TabAllowlistTest.test_tab_commands_ignore_confirmation_bypass_fields` | 92-109 | `self` | Never forward a confirmation bypass to bsk. |
| `TabAllowlistTest.test_tab_return_builds_the_expected_argv` | 111-140 | `self` | Build tab return with a JSON reply. |
| `TabAllowlistTest.test_tab_return_validates_ids` | 142-151 | `self` | Refuse an invalid tab id or a missing session. |

### `test_allowlist_wheel_proxy.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `client_commands` | 20-26 | none | Read the command names from the client allowlist. |
| `WheelClientAllowlistTest.test_wheel_is_in_the_proxy_allowlist` | 32-34 | `self` | Expose wheel in the Python command registry. |
| `WheelClientAllowlistTest.test_wheel_is_in_the_client_allowlist` | 36-38 | `self` | Expose wheel in the calling-side allowlist. |
| `WheelClientAllowlistTest.test_client_and_proxy_allowlists_are_equal` | 40-45 | `self` | Keep the client list equal to the proxy registry. |
| `WheelTabPreflightTest.test_wheel_with_a_tab_id_runs_the_ownership_preflight` | 51-84 | `self` | Run the ownership check first, then the wheel command. |
| `WheelTabPreflightTest.test_a_user_tab_wheel_is_refused_and_never_runs` | 86-116 | `self` | Return 403 tab_not_owned for a user tab. |

### `test_allowlist_wheel_validation.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `WheelValidationTest.test_wheel_requires_a_session` | 12-21 | `self` | Refuse wheel without a valid sessionId. |
| `WheelValidationTest.test_wheel_refuses_an_invalid_ref_or_both_targets` | 23-34 | `self` | Refuse a malformed ref or both targets together. |
| `WheelValidationTest.test_wheel_rejects_bad_deltas` | 36-69 | `self` | Refuse booleans, non-finite values, empties and text. |
| `WheelValidationTest.test_wheel_rejects_out_of_range_deltas` | 71-100 | `self` | Refuse a delta outside the absolute bound and accept it. |
| `WheelValidationTest.test_wheel_requires_a_nonzero_delta` | 102-119 | `self` | Refuse both deltas missing or zero and name both fields. |
| `WheelValidationTest.test_wheel_rejects_bad_modifiers` | 121-144 | `self` | Refuse unknown and empty modifier tokens. |
| `WheelValidationTest.test_wheel_rejects_timeouts_outside_the_bounds` | 146-160 | `self` | Accept only timeoutMs inside 1..60000. |
| `WheelValidationTest.test_wheel_rejects_flag_shaped_options_and_bad_expect` | 162-178 | `self` | Refuse flag-shaped options and malformed JSON. |
| `BoundedNumberTest.test_bounded_number_accepts_numbers_and_numeric_strings` | 184-200 | `self` | Parse ints, floats and numeric strings within the bounds. |
| `BoundedNumberTest.test_bounded_number_rejects_bad_values` | 202-229 | `self` | Refuse booleans, empties and non-finite values. |
| `BoundedNumberTest.test_bounded_number_checks_bounds_inclusively` | 231-247 | `self` | Accept the bounds themselves and refuse values past them. |

### `test_allowlist_wheel.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `WheelAllowlistTest.test_wheel_with_a_selector_builds_the_expected_argv` | 11-31 | `self` | Target the grid container with a CSS selector. |
| `WheelAllowlistTest.test_wheel_with_a_reference_builds_the_expected_argv` | 33-56 | `self` | Target the grid container with a VOM reference. |
| `WheelAllowlistTest.test_wheel_without_a_target_builds_the_expected_argv` | 58-81 | `self` | Allow an untargeted wheel on the page. |
| `WheelAllowlistTest.test_wheel_accepts_both_axes_and_preserves_text` | 83-118 | `self` | Pass both axes in their stripped numeric text. |
| `WheelAllowlistTest.test_wheel_omits_a_zero_axis` | 120-135 | `self` | Omit a zero axis without refusing the call. |
| `WheelAllowlistTest.test_wheel_forwards_modifiers` | 137-187 | `self` | Lowercase and join the comma-separated modifiers. |
| `WheelAllowlistTest.test_wheel_forwards_timeout` | 189-219 | `self` | Send the timeout in milliseconds. |
| `WheelAllowlistTest.test_wheel_forwards_observation_context_expect_and_json` | 221-251 | `self` | Forward the action options and the JSON envelope. |
| `WheelAllowlistTest.test_wheel_keeps_the_exact_option_order` | 253-300 | `self` | Emit every option in the documented order. |
| `WheelAllowlistTest.test_wheel_forwards_tab_id_after_the_session` | 302-328 | `self` | Pass --tab-id after --session before the target. |

### `test_auth_timing.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `ConstantTimeCompareTest.setUp` | 17-19 | `self` | Capture the source of the authorization helper. |
| `ConstantTimeCompareTest.test_the_comparison_uses_compare_digest` | 21-23 | `self` | Use secrets.compare_digest for the token check. |
| `ConstantTimeCompareTest.test_the_comparison_is_not_plain_equality` | 25-27 | `self` | Do not compare the token with plain equality. |
| `ConstantTimeCompareTest.test_the_comparison_receives_both_sides_in_full` | 29-34 | `self` | Pass the full header token and the full stored token. |

### `test_docs.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `tracked_files` | 67-76 | none | Yield every file the leak scan should inspect. |
| `NoLeaksTest.test_no_file_carries_an_environment_value` | 82-96 | `self` | Flag private addresses, paths and tokens in tracked files. |
| `NoLeaksTest.test_no_env_file_is_tracked` | 98-103 | `self` | Require the real .env to stay out of the tree. |
| `NoLeaksTest.test_a_token_file_is_gitignored` | 105-108 | `self` | Ignore .env in git. |
| `DocsTest.test_setup_docs_tag_every_step` | 114-123 | `self` | Tag each setup step with its owner. |
| `DocsTest.test_every_doc_exists` | 125-131 | `self` | Require every declared document to exist. |
| `DocsTest.test_the_readme_links_every_doc` | 133-146 | `self` | Link every documentation file from the README. |
| `DocsTest.test_the_human_only_list_exists` | 148-153 | `self` | Keep the human-only handover list in the agent setup doc. |

### `test_env_example.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `documented_keys` | 12-21 | none | Return the setting names listed in .env.example. |
| `EnvExampleTest.test_it_exists_and_carries_no_deployment_value` | 33-52 | `self` | Refuse any deployment value in the example file. |
| `EnvExampleTest.test_every_setting_the_proxy_reads_is_documented` | 54-62 | `self` | Document every setting the proxy reads. |
| `EnvExampleTest.test_the_required_settings_are_marked_required` | 64-74 | `self` | Mark the token and the bsk path as required. |
| `EnvExampleTest.test_the_example_is_not_gitignored` | 76-80 | `self` | Keep the example tracked and the real .env ignored. |

### `test_install_carryover.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_extract_blocks` | 20-30 | `text: str` | Extract the env loader and writer blocks from the installer. |
| `EnvCarryOverTest.setUp` | 36-47 | `self` | Create a temporary install and source env. |
| `EnvCarryOverTest.build_env` | 49-72 | `self` | Run the installer's loader and writer in a sandbox. |
| `EnvCarryOverTest.test_every_setting_and_unknown_key_reach_the_installed_file` | 74-81 | `self` | Preserve known settings and unknown keys in .env. |
| `EnvCarryOverTest.test_the_file_is_written_with_mode_600` | 83-87 | `self` | Write the installed .env with mode 600. |
| `EnvCarryOverTest.test_an_exported_value_overrides_the_file` | 89-115 | `self` | Let an exported value override the source .env. |

### `test_install_envfile.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `run` | 13-24 | `args, env=None` | Run the installer with the ambient BSK settings removed. |
| `InstallFromEnvFileTest.setUp` | 30-41 | `self` | Create a filled .env for each test. |
| `InstallFromEnvFileTest.test_it_reads_the_token_and_the_bsk_path_from_the_file` | 43-48 | `self` | Read the token, bind, port and bsk path from .env. |
| `InstallFromEnvFileTest.test_an_exported_value_still_wins_over_the_file` | 50-57 | `self` | Let an exported value override the file. |
| `InstallFromEnvFileTest.test_a_missing_file_with_no_exported_token_fails_clearly` | 59-66 | `self` | Fail clearly when the env file is absent and has no token. |
| `InstallFromEnvFileTest.test_the_example_alone_is_not_a_usable_configuration` | 68-73 | `self` | Fail when only the shipped example is supplied. |
| `InstallFromEnvFileTest.test_a_quoted_value_is_accepted` | 75-81 | `self` | Accept a quoted token in the env file. |
| `InstallFromEnvFileTest.test_a_comment_and_a_blank_line_are_ignored` | 83-91 | `self` | Ignore blank lines and comments in the env file. |
| `InstallFromEnvFileTest.test_a_crlf_env_file_is_handled` | 93-101 | `self` | Accept an env file copied from Windows with CRLF. |

### `test_installer.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `run` | 13-26 | `args, env=None` | Run the installer without ambient BSK settings. |
| `InstallerTest.test_refuses_without_a_token` | 32-36 | `self` | Refuse an install without a token. |
| `InstallerTest.test_refuses_a_short_token` | 38-45 | `self` | Refuse a token shorter than 16 characters. |
| `InstallerTest.test_refuses_without_a_bsk_path` | 47-51 | `self` | Refuse an install without the bsk path. |
| `InstallerTest.test_refuses_a_bsk_path_that_is_not_executable` | 53-63 | `self` | Refuse a bsk path that is not executable. |
| `InstallerTest.test_a_dry_run_with_valid_inputs_succeeds_and_writes_nothing` | 65-79 | `self` | Accept valid dry-run inputs without installing a unit. |
| `InstallerTest.test_the_script_has_no_carriage_returns` | 81-88 | `self` | Refuse a CRLF copy of the installer. |
| `InstallerTest.test_an_unknown_argument_is_refused` | 90-97 | `self` | Refuse an unknown installer argument. |
| `InstallerTest.test_it_installs_the_package_and_config_json` | 99-104 | `self` | Copy the package and config.json beside the launcher. |

### `test_leak_guard.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `LeakGuardTest.test_each_probe_is_flagged_by_the_matching_rule` | 31-44 | `self` | Flag every probe with the rule it names. |
| `LeakGuardTest.test_documented_placeholders_are_not_flagged` | 46-64 | `self` | Do not flag documented loopback and wildcard placeholders. |
| `LeakGuardTest.test_the_allowed_list_covers_the_documented_addresses` | 66-69 | `self` | Keep the documented placeholder addresses allowed. |

### `test_open_recovery_failures.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `OpenRecoveryFailuresTest.test_ambiguous_or_mismatched_candidates_fail_closed` | 21-86 | `self` | Return the original failure without sync on ambiguity. |
| `OpenRecoveryFailuresTest.test_unusable_session_listings_skip_recovery` | 88-147 | `self` | Keep the original failure when a listing is unusable. |
| `OpenRecoveryFailuresTest.test_non_marker_failure_does_not_recover` | 149-189 | `self` | Never recover when the failure has no marker. |

### `test_open_recovery.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `session_table` | 18-20 | `*entries` | Encode session entries as the JSON session list bsk prints. |
| `open_failure` | 23-34 | `data=MARKER` | Encode the structured open error bsk prints for the marker. |
| `make_recovery_fake` | 37-97 | `work, before, after, *, open_exit=1, open_stdout='', open_stderr='', open_sleep=0, after_exit=0, sync_exit=0, sync_stdout='', sync_stderr='', sync_sleep=0` | Build a fake bsk that scripts session lists, open and sync. |
| `OpenRecoveryTest.test_recovered_open_returns_the_sync_reply_with_session_fields` | 103-164 | `self` | Detect the new session and recover it with one sync. |
| `OpenRecoveryTest.test_failed_recovery_enriches_the_original_open_failure` | 166-214 | `self` | Enrich the original failure when the recovery sync fails. |
| `OpenRecoveryTest.test_explicit_session_id_recovers_without_a_session_lookup` | 216-249 | `self` | Use the explicit sessionId without listing sessions. |
| `OpenRecoveryTest.test_explicit_session_id_failure_has_no_session_created_flag` | 251-282 | `self` | Mark only a detected new session as created. |
| `OpenRecoveryTest.test_successful_open_is_returned_unchanged` | 284-314 | `self` | Return an ok open reply without recovery. |

### `test_proxy.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `make_fake` | 18-25 | `script` | Write an executable shell script and return its path. |
| `make_tab_fake` | 28-44 | `log_file, marker, tabs_stdout, main_stdout='main ok'` | Build a fake bsk that logs argv and answers the tab list. |
| `ProxyServer.__init__` | 50-56 | `self, env, fake_bsk=None` | Store the environment and the optional fake bsk path. |
| `ProxyServer.__enter__` | 58-84 | `self` | Start the proxy and wait until it prints its port. |
| `ProxyServer.__exit__` | 86-96 | `self, *exc` | Stop the proxy process and close its pipes. |
| `ProxyServer.request` | 98-119 | `self, method, path, body=None, token='t' * 24` | Send one HTTP request and decode its JSON reply. |
| `ProxyServer.get_json` | 121-123 | `self, path, **kw` | Send a GET request and return its JSON body. |
| `ProxyServer.post_json` | 125-127 | `self, body, token='t' * 24` | Send a POST request to the command endpoint. |
| `AuthTest.test_health_answers_without_auth` | 133-139 | `self` | Answer /health without a token. |
| `AuthTest.test_post_without_token_is_rejected` | 141-149 | `self` | Reject a POST that carries no bearer token. |
| `AuthTest.test_wrong_token_is_rejected` | 151-158 | `self` | Reject a POST with the wrong bearer token. |
| `AuthTest.test_proxy_refuses_to_start_without_a_token` | 160-174 | `self` | Refuse to start when the token is empty. |
| `AuthTest.test_proxy_refuses_a_short_token` | 176-189 | `self` | Refuse to start when the token is too short. |
| `TabPreflightTest.test_an_owned_agent_tab_runs_preflight_then_the_command` | 195-222 | `self` | Run the ownership check first, then the command. |
| `TabPreflightTest.test_a_user_or_foreign_tab_is_refused_and_never_runs` | 224-259 | `self` | Return 403 tab_not_owned for a foreign or user tab. |
| `TabPreflightTest.test_a_preflight_failure_propagates_and_never_runs` | 261-293 | `self` | Forward bsk's error when the ownership check itself fails. |
| `TabPreflightTest.test_borrow_and_calls_without_a_tab_id_skip_the_preflight` | 295-330 | `self` | Never preflight borrow, a plain command or an ignored id. |

### `test_runtime.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `DaemonDiagnosisTest.test_breakaway_error_carries_a_hint` | 20-35 | `self` | Return the daemon hint for the Windows breakaway error. |
| `DaemonDiagnosisTest.test_a_plain_failure_carries_no_hint` | 37-49 | `self` | Leave hint out for a plain browser failure. |
| `DaemonDiagnosisTest.test_success_passes_stdout_through` | 51-60 | `self` | Pass stdout through on a successful call. |
| `DaemonDiagnosisTest.test_the_child_never_gets_auto_start` | 62-72 | `self` | Export BSK_AUTO_START=0 to every child. |
| `DaemonDiagnosisTest.test_a_missing_binary_is_reported_not_raised` | 74-82 | `self` | Report a missing bsk binary without raising. |
| `DaemonDiagnosisTest.test_unknown_command_returns_400_and_never_runs_the_binary` | 84-98 | `self` | Refuse an unknown command before starting the binary. |
| `StructuredReplyTest.test_a_bsk_json_error_is_passed_through_with_its_fields` | 104-129 | `self` | Forward every structured error field from bsk. |
| `StructuredReplyTest.test_request_id_and_target_are_audited_without_payload` | 131-164 | `self` | Audit the request id and dialog target, never the payload. |
| `StructuredReplyTest.test_proxy_level_errors_carry_a_code_and_request_id` | 166-179 | `self` | Carry errorCode and requestId on proxy-level errors. |
| `StructuredReplyTest.test_output_is_capped_and_marked_when_it_exceeds_the_limit` | 181-196 | `self` | Cap stdout and mark the reply when it is truncated. |
| `StructuredReplyTest.test_borrow_unknown_outcome_is_forwarded_and_audited` | 198-241 | `self` | Forward borrow_outcome_unknown and audit the tab id. |
| `TabPreflightFailureTest.test_a_malformed_tab_list_fails_closed` | 247-278 | `self` | Report tab_check_failed for output outside the tab shape. |
| `TabPreflightFailureTest.test_a_truncated_tab_list_fails_closed` | 280-311 | `self` | Treat a capped tab list as unreadable, never as ownership. |
| `TabPreflightFailureTest.test_preflight_refusals_are_audited_with_target_and_code` | 313-348 | `self` | Audit tab_not_owned and tab_check_failed with targetId. |

### `test_uninstaller.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `run` | 13-26 | `args, env=None, script=SCRIPT` | Run the uninstaller with the ambient BSK settings removed. |
| `UninstallerTest.test_the_script_exists_and_is_ported` | 32-42 | `self` | Require the script and Unix line endings. |
| `UninstallerTest.test_a_dry_run_lists_what_it_would_remove_and_touches_nothing` | 44-59 | `self` | Print a removal plan without deleting anything. |
| `UninstallerTest.test_it_refuses_a_directory_that_does_not_look_like_an_install` | 61-71 | `self` | Refuse a directory that lacks the bridge launcher. |
| `UninstallerTest.test_it_refuses_a_dangerous_directory` | 73-79 | `self` | Refuse the obvious dangerous install directories. |
| `UninstallerTest.test_an_unknown_argument_is_refused` | 81-88 | `self` | Refuse an unknown uninstaller argument. |
| `UninstallerTest.test_keep_files_skips_the_removal` | 90-99 | `self` | Skip file removal when --keep-files is given. |
<!-- agents-index:end -->
