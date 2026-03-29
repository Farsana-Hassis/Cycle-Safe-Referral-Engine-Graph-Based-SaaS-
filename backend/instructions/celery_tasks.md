# Celery Task & Rewards Distribution

## Conventions
- **Identifiers**: All background Celery tasks STRICTLY consume and manipulate integer sequences (`BIGINT`). No string UUIDs should enter or exit the async task scope.
- **Broker**: Redis defaults to `redis://localhost:6379/1`. Celery result backend targets `redis://localhost:6379/2`.

## Rewards Distribution
When a user is successfully enrolled in the system:
1. API router enqueue operation triggers `distribute_rewards.delay(new_user_int_id, referral_int_id)`.
2. Task iterates up `REWARD_DEPTH` (default: 3) levels tracing the ancestor tree using `referred_by` pointers.
3. Direct referrals (level 1) earn `REWARD_LEVEL_1`, grandparents `REWARD_LEVEL_2`, great-grandparents `REWARD_LEVEL_3`.
4. Values accrue inside the `reward_balance` integer map of the targeted user.
5. All operations run isolated from the web-server execution block.
6. The Celery agent populates the `activity_log` tracing each reward action.
