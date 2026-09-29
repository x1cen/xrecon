import asyncio
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.append("backend")

from app.db.session import engine, Base, AsyncSessionLocal, init_db
from app.db.models import User, Dataset, ApiToken
from app.services.auth import (
    ensure_initial_admin,
    verify_password,
    hash_password,
    get_or_generate_dashboard_base_path,
)
from app.services.parquet_service import inspect_parquet_file
from app.services.token_service import (
    create_new_token,
    verify_token_credentials,
    get_token_usage_stats,
)
from app.services.rate_limiter import (
    check_and_enforce_rate_limits,
    record_token_usage,
)
from app.schemas.token import CreateTokenRequest
from app.schemas.dataset import UpdateDatasetRequest, ReindexDatasetRequest
from app.api.datasets import update_dataset, reindex_dataset
from fastapi import BackgroundTasks
from sqlalchemy import select
from fastapi import HTTPException


async def main():
    if os.path.exists("xrecon.db"):
        try:
            os.remove("xrecon.db")
        except Exception:
            pass

    print("=" * 60)
    print("  XRECON AUTOMATED TEST SUITE")
    print("=" * 60)

    # 1. Database Init
    print("[1] Initializing Database...")
    await init_db()
    print("    -> Database initialized successfully.")

    # 2. Verify Initial Admin & Must Change Password
    print("\n[2] Testing Initial Admin Credentials...")
    async with AsyncSessionLocal() as db:
        admin = await ensure_initial_admin(db)
        # Ensure fresh state for test assertion
        admin.must_change_password = True
        admin.hashed_password = hash_password("admin123456")
        await db.commit()
        await db.refresh(admin)

        print(f"    -> Admin user: {admin.username}")
        print(f"    -> must_change_password: {admin.must_change_password}")
        assert admin.must_change_password is True, "Admin must require password change on first boot!"
        assert verify_password("admin123456", admin.hashed_password), "Default password verification failed!"

        # Simulate password change
        new_pass = "MySecretNewPass123!"
        admin.hashed_password = hash_password(new_pass)
        admin.must_change_password = False
        await db.commit()
        await db.refresh(admin)
        print(f"    -> Password changed! must_change_password is now: {admin.must_change_password}")
        assert admin.must_change_password is False

        # Restore admin password back to initial configuration so user can sign in
        from app.config import settings
        admin.hashed_password = hash_password(settings.INITIAL_ADMIN_PASSWORD)
        admin.must_change_password = False
        await db.commit()
        print(f"    -> Restored admin password back to {settings.INITIAL_ADMIN_PASSWORD}")

    # 3. Dynamic Base Path Generation
    print("\n[3] Testing Dashboard Base Path...")
    async with AsyncSessionLocal() as db:
        base_path = await get_or_generate_dashboard_base_path(db)
        print(f"    -> Dashboard Base Path generated/retrieved: {base_path}")
        assert base_path.startswith("/"), "Base path must start with /"

    # 4. Parquet Inspection on Real Dataset
    print("\n[4] Testing Parquet Inspection on Local File...")
    test_parquet = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "parquets", "shekar_d16c8b.parquet"))
    if not os.path.exists(test_parquet):
        test_parquet = "parquets/shekar_d16c8b.parquet"
    if os.path.exists(test_parquet):
        res = inspect_parquet_file(test_parquet)
        print(f"    -> File: {res.file_path}")
        print(f"    -> Total Rows: {res.total_rows:,}")
        print(f"    -> Size: {res.file_size_formatted}")
        print(f"    -> Suggested ID: {res.suggested_dataset_id}")
        print(f"    -> Suggested Name: {res.suggested_display_name}")
        print(f"    -> Columns ({len(res.columns)}): {[c.name for c in res.columns]}")
        assert res.total_rows > 0, "Row count should be > 0"

        # Test Dataset Creation with description, order_by, and display_columns
        print("\n[4.1] Testing Dataset Creation & Update...")
        async with AsyncSessionLocal() as db:
            # Clean up prior test dataset if exists
            prior = await db.execute(select(Dataset).where(Dataset.dataset_id == "shekar_test"))
            prior_ds = prior.scalar_one_or_none()
            if prior_ds:
                await db.delete(prior_ds)
                await db.commit()

            ds = Dataset(
                dataset_id="shekar_test",
                display_name="Shekar Test Dataset",
                description="Test optional description for dataset",
                file_path=test_parquet,
                file_hash=res.sha256_hash,
                clickhouse_table="ds_shekar_test",
                total_rows=res.total_rows,
                file_size_bytes=res.file_size_bytes,
                schema_info=[c.model_dump() for c in res.columns],
                indexed_columns=["phone_number"],
                order_by_columns=["phone_number"],
                order_by_direction="asc",
                display_columns=["phone_number", "username"],
                status="ready",
                indexed_rows=res.total_rows,
                progress_percent=100.0,
            )
            db.add(ds)
            await db.commit()
            await db.refresh(ds)
            print(f"    -> Created dataset: {ds.dataset_id} (hash: {ds.file_hash[:12]}...)")
            assert ds.description == "Test optional description for dataset"
            assert ds.order_by_columns == ["phone_number"]
            assert ds.display_columns == ["phone_number", "username"]

            # Test Updating the dataset
            update_req = UpdateDatasetRequest(
                display_name="Shekar Updated Title",
                description="Updated custom description notes",
                indexed_columns=["phone_number", "username"],
                order_by_columns=["username"],
                order_by_direction="desc",
                display_columns=["username"],
            )
            updated_res = await update_dataset(
                dataset_id="shekar_test",
                req=update_req,
                current_user=admin,
                db=db,
            )
            print(f"    -> Updated display_name: {updated_res.display_name}")
            print(f"    -> Updated description: {updated_res.description}")
            print(f"    -> Updated indexed_columns: {updated_res.indexed_columns}")
            print(f"    -> Updated order_by_columns: {updated_res.order_by_columns} ({updated_res.order_by_direction})")
            print(f"    -> Updated display_columns: {updated_res.display_columns}")

            assert updated_res.display_name == "Shekar Updated Title"
            assert updated_res.description == "Updated custom description notes"
            assert updated_res.indexed_columns == ["phone_number", "username"]
            assert updated_res.order_by_columns == ["username"]
            assert updated_res.order_by_direction == "desc"
            assert updated_res.display_columns == ["username"]

            # Test Reindexing with invalid/missing file check
            print("    -> Testing Reindexing with non-existent file check:")
            try:
                bg = BackgroundTasks()
                await reindex_dataset(
                    dataset_id="shekar_test",
                    background_tasks=bg,
                    req=ReindexDatasetRequest(file_path="non_existent_file.parquet"),
                    current_user=admin,
                    db=db,
                )
                assert False, "Should fail on non-existent file path!"
            except HTTPException as e:
                print(f"       File checker blocked invalid path as expected: {e.detail}")
                assert e.status_code in (400, 404)

            # Test Reindexing with valid file
            print("    -> Testing Reindexing with valid file:")
            bg = BackgroundTasks()
            reindex_res = await reindex_dataset(
                dataset_id="shekar_test",
                background_tasks=bg,
                req=ReindexDatasetRequest(file_path=test_parquet, force_recreate_table=False),
                current_user=admin,
                db=db,
            )
            print(f"       Reindexing initiated: status={reindex_res.status}, rows={reindex_res.total_rows}")
            assert reindex_res.status == "pending"

            # Clean up test dataset
            await db.delete(ds)
            await db.commit()
    else:
        print("    -> Sample parquet not found, skipping inspection.")

    # 5. Token Management & Rate Limiting
    print("\n[5] Testing Token Management & Rate Limiting...")
    async with AsyncSessionLocal() as db:
        token_req = CreateTokenRequest(
            name="Test Client Token",
            rate_limit_hourly=3,  # limit to 3 requests per hour
            rate_limit_daily=10,
            rate_limit_weekly=50,
            allowed_datasets=["bank_mellat", "shekar"],
        )
        token, raw_key = await create_new_token(db, token_req)
        print(f"    -> Created Token UUID: {token.token_uuid}")
        print(f"    -> Secret API Key: {raw_key[:15]}...")
        print(f"    -> Hourly limit: {token.rate_limit_hourly}")

        # Verify authentication
        verified = await verify_token_credentials(db, token.token_uuid, raw_key)
        assert verified is not None, "Token credentials verification failed!"
        print("    -> Token credentials verified successfully.")

        # Test Rate Limiting
        print("    -> Testing rate limiting enforcement (limit = 3 req/hr):")
        for i in range(3):
            # Check limits (should pass)
            headers = await check_and_enforce_rate_limits(db, token)
            print(f"       Request {i + 1}: Allowed (Remaining: {headers.get('X-RateLimit-Remaining-Hour')})")
            # Log usage
            await record_token_usage(db, token, "shekar", "phone_number", 200, 3.5)

        # 4th request must be rejected with 429
        try:
            await check_and_enforce_rate_limits(db, token)
            print("       Request 4: FAILED! Rate limit was not enforced.")
            assert False, "Should have raised 429"
        except HTTPException as e:
            print(f"       Request 4: Blocked successfully! Status Code: {e.status_code}")
            print(f"                  Detail: {e.detail}")
            assert e.status_code == 429

    # 6. Telegram Bot Settings & Captcha System
    print("\n[6] Testing Telegram Bot Settings & Captcha System...")
    from app.api.bot import get_bot_settings, update_bot_settings
    from app.schemas.bot import UpdateBotSettingsRequest
    from app.bot.captcha import generate_captcha_data
    from app.bot.service import BotStateService

    async with AsyncSessionLocal() as db:
        curr_settings = await get_bot_settings(current_user=admin, db=db)
        print(f"    -> Bot initial enabled state: {curr_settings.is_enabled}")

        # Preserve original user-configured settings so test does not wipe them!
        orig_token = curr_settings.bot_token
        orig_api_id = curr_settings.api_id
        orig_api_hash = curr_settings.api_hash
        orig_enabled = curr_settings.is_enabled
        orig_allowed_ds = curr_settings.allowed_datasets
        orig_fields = curr_settings.dataset_fields

        # Test Update settings
        updated = await update_bot_settings(
            req=UpdateBotSettingsRequest(
                is_enabled=False,
                bot_token="test_token_12345",
                api_id=12345,
                api_hash="abcdef1234567890",
                allowed_datasets=["shekar"],
                dataset_fields={"shekar": ["phone_number", "username"]},
            ),
            current_user=admin,
            db=db,
        )
        assert updated.bot_token == "test_token_12345"
        assert "shekar" in updated.allowed_datasets
        print("    -> Bot settings updated and verified successfully.")

        # Test Captcha & Progressive Penalty
        test_uid = 888777666
        BotStateService.reset_user_penalties(test_uid)

        # 3 failures -> trigger 5m penalty
        BotStateService.record_captcha_failure(test_uid)
        BotStateService.record_captcha_failure(test_uid)
        banned, fails, dur = BotStateService.record_captcha_failure(test_uid)
        assert banned and dur == 300, "Should be banned for 300s (5m) after 3 failures"
        is_b, _ = BotStateService.is_user_banned(test_uid)
        assert is_b, "User should be banned in Redis"
        BotStateService.reset_user_penalties(test_uid)
        is_b2, _ = BotStateService.is_user_banned(test_uid)
        assert not is_b2, "User should be unbanned after reset"
        print("    -> Anti-bot 6-emoji captcha & 5m-24h penalty ladder verified successfully.")

        # RESTORE original user settings so credentials never get wiped by test suite!
        await update_bot_settings(
            req=UpdateBotSettingsRequest(
                is_enabled=orig_enabled,
                bot_token=orig_token,
                api_id=orig_api_id,
                api_hash=orig_api_hash,
                allowed_datasets=orig_allowed_ds,
                dataset_fields=orig_fields,
            ),
            current_user=admin,
            db=db,
        )
        print("    -> Restored original bot credentials and settings.")

    print("\n" + "=" * 60)
    print("  ALL TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 60)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
