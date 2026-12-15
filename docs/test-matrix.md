# Test matrix

API tests are in `tests/api/`, unit tests in `tests/unit/`.

## Scenario (test_scenario.py)

| ID | Requirement | Test |
|---|---|---|
| TC01 | Four users register | test_tc01_four_users_register |
| TC02 | Four users log in | test_tc02_four_users_log_in |
| TC03 | Request without token rejected | test_tc03_request_without_token_is_rejected |
| TC04 | Olga creates a Tech post | test_tc04_olga_creates_tech_post_with_expiry |
| TC05 | Nick creates a Tech post | test_tc05_tc06_others_create_tech_posts[tc05_nick] |
| TC06 | Mary creates a Tech post | test_tc05_tc06_others_create_tech_posts[tc06_mary] |
| TC07 | Three Tech posts, no activity | test_tc07_tech_has_three_posts_with_no_activity |
| TC08 | Nick and Olga like Mary's post | test_tc08_nick_and_olga_like_marys_post |
| TC09 | Nestor likes and dislikes | test_tc09_nestor_likes_nick_and_dislikes_mary |
| TC10 | Counts are correct | test_tc10_counts_are_correct |
| TC11 | Mary cannot like her own post | test_tc11_mary_cannot_like_her_own_post |
| TC12 | Two comments each | test_tc12_nick_and_olga_add_two_comments_each |
| TC13 | Browsing shows counts and comments | test_tc13_browsing_shows_counts_and_comments |
| TC14 | Nestor creates a Health post | test_tc14_nestor_creates_health_post |
| TC15 | Health browsing | test_tc15_health_browsing_returns_nestors_post |
| TC16 | Mary comments on Health post | test_tc16_mary_comments_on_health_post |
| TC17 | No reaction after expiry | test_tc17_no_interaction_after_expiry |
| TC18 | Expired post stays readable | test_tc18_expired_post_stays_readable |
| TC19 | No expired Sport posts | test_tc19_no_expired_sport_posts |
| TC20 | Mary's post is most active | test_tc20_marys_post_is_most_active |

## Additional cases

| Requirement | Test |
|---|---|
| Duplicate registration | test_duplicate_registration_is_rejected |
| Incorrect login | test_incorrect_login_is_rejected |
| Passwords are hashed | test_password_is_stored_as_a_hash |
| Missing token on every business endpoint | test_business_endpoints_require_a_token |
| Invalid token | test_malformed_token_is_rejected, test_token_signed_with_another_secret_is_rejected |
| Expired token | test_expired_token_is_rejected |
| Invalid input | test_invalid_registration_is_rejected, test_invalid_post_is_rejected, test_invalid_filter_or_topic_is_rejected |
| Missing resources | test_missing_post_gives_404 |
| Repeated and switched reactions | test_repeated_and_switched_reactions; unit: test_repeating_a_reaction_does_not_add_another, test_switching_replaces_the_previous_reaction |
| Empty comments | test_empty_comment_is_rejected |
| Multiple-topic posts | test_post_appears_under_each_of_its_topics |
| Ranking ties | test_ranking_tie_goes_to_newest_post, test_ranking_tie_with_equal_time_goes_to_lowest_id; unit: test_tie_goes_to_newest_post, test_equal_timestamps_go_to_lowest_id |
| Empty ranking | test_most_active_is_empty_without_live_posts; unit: test_no_live_posts_gives_no_result |
| Expiry before, at and after | test_expiry_boundary; unit: test_status_at_expiry_boundary |
| Repeated reaction after expiry | test_repeating_a_reaction_after_expiry_is_rejected |
| Data survives reopening | test_data_survives_reopening_the_database |