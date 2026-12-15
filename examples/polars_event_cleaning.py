import polars as pl

# Synthetic developer activity data
df = pl.DataFrame({
    "event_id": ["E001", "E002", "E002", "E003"],
    "user_id": ["DEV01", "DEV02", "DEV02", None],
    "source": ["GitHub", "Slack", "Slack", "Jira"]
})

print("Original Data:")
print(df)

# Remove duplicate events
cleaned_df = df.unique(
    subset=["source", "event_id"],
    maintain_order=True
)

# Remove records with missing user IDs
cleaned_df = cleaned_df.drop_nulls(
    subset=["user_id"]
)

print("\nCleaned Data:")
print(cleaned_df)

print("\nOriginal Records:", df.height)
print("Valid Records:", cleaned_df.height)
print("Removed Records:", df.height - cleaned_df.height)