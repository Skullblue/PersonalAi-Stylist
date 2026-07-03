import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams, useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import {
  getOutfit,
  deleteOutfit,
  confirmWorn,
} from "../../api/outfits";

export default function OutfitDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const outfitId = Number(id);

  const { data: outfit, isLoading } = useQuery({
    queryKey: ["outfits", outfitId],
    queryFn: () => getOutfit(outfitId),
    enabled: !!outfitId,
  });

  const del = useMutation({
    mutationFn: () => deleteOutfit(outfitId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["outfits"] });
      navigate("/outfits");
    },
  });

  const wear = useMutation({
    mutationFn: () => confirmWorn(outfitId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["outfits", outfitId] });
      qc.invalidateQueries({ queryKey: ["outfits"] });
    },
  });

  if (isLoading)
    return <div className="text-center py-12 text-gray-400">Loading...</div>;
  if (!outfit)
    return <div className="text-center py-12 text-gray-400">Outfit not found</div>;

  return (
    <div className="max-w-2xl mx-auto space-y-4">
      <button
        onClick={() => navigate("/outfits")}
        className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700"
      >
        <ArrowLeft className="w-4 h-4" /> Back to Outfits
      </button>

      <div className="bg-white rounded-xl border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-xl font-semibold text-gray-900">
              Outfit #{outfit.id}
            </h2>
            <p className="text-sm text-gray-500 mt-1">
              Created {new Date(outfit.created_at).toLocaleDateString()}
            </p>
          </div>
          <div className="flex gap-2">
            {outfit.status !== "worn" && (
              <button
                onClick={() => wear.mutate()}
                disabled={wear.isPending}
                className="bg-green-600 text-white rounded-lg px-4 py-1.5 text-sm font-medium hover:bg-green-700 disabled:opacity-50"
              >
                {wear.isPending ? "..." : "Mark as Worn"}
              </button>
            )}
            <button
              onClick={() => {
                if (confirm("Delete this outfit?")) del.mutate();
              }}
              className="border border-red-300 text-red-600 rounded-lg px-4 py-1.5 text-sm hover:bg-red-50"
            >
              Delete
            </button>
          </div>
        </div>

        <div className="flex items-center gap-3 mb-6">
          <span
            className={`text-xs px-2.5 py-1 rounded-full font-medium ${
              outfit.status === "worn"
                ? "bg-green-100 text-green-700"
                : outfit.status === "saved"
                ? "bg-blue-100 text-blue-700"
                : "bg-yellow-100 text-yellow-700"
            }`}
          >
            {outfit.status}
          </span>
          {outfit.score != null && (
            <span className="text-sm text-gray-500">
              Score: {outfit.score.toFixed(2)}
            </span>
          )}
          {outfit.confirmed_worn_at && (
            <span className="text-sm text-gray-500">
              Worn on {new Date(outfit.confirmed_worn_at).toLocaleDateString()}
            </span>
          )}
        </div>

        <h3 className="text-sm font-medium text-gray-700 mb-3">Items</h3>
        <div className="space-y-3">
          {outfit.items.map((item) => (
            <div
              key={item.id}
              className="flex items-center gap-4 p-3 bg-gray-50 rounded-lg"
            >
              {item.image_path ? (
                <img
                  src={item.image_path}
                  alt={item.color}
                  className="w-14 h-14 rounded-lg object-cover"
                />
              ) : (
                <div className="w-14 h-14 rounded-lg bg-gray-200 flex items-center justify-center text-xs text-gray-400">
                  No img
                </div>
              )}
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900 truncate">
                  {item.color} {item.brand ? `- ${item.brand}` : ""}
                </p>
                <p className="text-xs text-gray-500">
                  {item.season} &middot; {item.occasion}
                </p>
              </div>
              <span className="text-xs text-gray-400">
                {item.condition_status}
              </span>
            </div>
          ))}
        </div>

        {outfit.reasoning_snapshot && Object.keys(outfit.reasoning_snapshot).length > 0 && (
          <div className="mt-6 p-3 bg-gray-50 rounded-lg">
            <p className="text-xs font-medium text-gray-500 mb-1">
              Reasoning
            </p>
            <pre className="text-xs text-gray-600 whitespace-pre-wrap">
              {JSON.stringify(outfit.reasoning_snapshot, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
