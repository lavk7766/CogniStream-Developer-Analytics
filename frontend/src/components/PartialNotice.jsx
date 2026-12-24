export default function PartialNotice({ fields }) {
  return (
    <p className="mb-4 rounded-tremor-default border border-amber-300 bg-amber-50 px-4 py-2 text-tremor-label text-amber-800">
      The API response was incomplete. Missing values are shown as 0. Missing fields: {fields.join(", ")}.
    </p>
  );
}
