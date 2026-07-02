from src.validation.validator import validate_orders, deduplicate_orders


def test_valid_row_passes(sample_normalized_df):
    valid_df, invalid_df = validate_orders(sample_normalized_df)
    assert "LEG-100001" in valid_df["order_id"].values


def test_missing_email_is_quarantined(sample_normalized_df):
    _, invalid_df = validate_orders(sample_normalized_df)
    row = invalid_df[invalid_df["order_id"] == "LEG-100002"]
    assert len(row) == 1
    assert "customer_email" in row.iloc[0]["failure_reasons"]


def test_null_date_is_quarantined(sample_normalized_df):
    _, invalid_df = validate_orders(sample_normalized_df)
    row = invalid_df[invalid_df["order_id"] == "LEG-100003"]
    assert len(row) == 1
    assert "order_date" in row.iloc[0]["failure_reasons"]


def test_negative_amount_is_quarantined(sample_normalized_df):
    _, invalid_df = validate_orders(sample_normalized_df)
    row = invalid_df[invalid_df["order_id"] == "LEG-100004"]
    assert len(row) == 1
    assert "amount" in row.iloc[0]["failure_reasons"]


def test_invalid_currency_is_quarantined(sample_normalized_df):
    _, invalid_df = validate_orders(sample_normalized_df)
    row = invalid_df[invalid_df["order_id"] == "LEG-100005"]
    assert len(row) == 1
    assert "currency" in row.iloc[0]["failure_reasons"]


def test_invalid_status_is_quarantined(sample_normalized_df):
    _, invalid_df = validate_orders(sample_normalized_df)
    row = invalid_df[invalid_df["order_id"] == "LEG-100006"]
    assert len(row) == 1
    assert "status" in row.iloc[0]["failure_reasons"]


def test_invalid_country_is_quarantined(sample_normalized_df):
    _, invalid_df = validate_orders(sample_normalized_df)
    row = invalid_df[invalid_df["order_id"] == "LEG-100007"]
    assert len(row) == 1
    assert "country" in row.iloc[0]["failure_reasons"]


def test_zero_quantity_is_quarantined(sample_normalized_df):
    _, invalid_df = validate_orders(sample_normalized_df)
    row = invalid_df[invalid_df["order_id"] == "LEG-100008"]
    assert len(row) == 1
    assert "quantity" in row.iloc[0]["failure_reasons"]


def test_deduplication_keeps_earliest(sample_normalized_df):
    valid_df, _ = validate_orders(sample_normalized_df)
    deduped_df, dup_df = deduplicate_orders(valid_df)

    matches = deduped_df[deduped_df["order_id"] == "LEG-100001"]
    assert len(matches) == 1
    assert matches.iloc[0]["raw_id"] == "r1"  # the earlier-ingested one

    dup_matches = dup_df[dup_df["order_id"] == "LEG-100001"]
    assert len(dup_matches) == 1
    assert dup_matches.iloc[0]["raw_id"] == "r9"


def test_valid_and_invalid_counts_sum_to_total(sample_normalized_df):
    valid_df, invalid_df = validate_orders(sample_normalized_df)
    assert len(valid_df) + len(invalid_df) == len(sample_normalized_df)
