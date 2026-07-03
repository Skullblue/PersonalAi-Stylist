import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Sparkles } from "lucide-react";
import { generateOutfits, listOutfits } from "../../api/outfits";
import type { ScoredOutfit } from "../../types";

export default function OutfitsPage() {
  const [season, setSeason] = useState("");
  const [occasion, setOccasion] = useState("");
  const [results, setResults] = useState<ScoredOutfit[] | null>(null);

  const { data: outfits, isLoading } = useQuery({
    queryKey: ["outfits"],
    queryFn: listOutfits,
  });

  const gen = useMutation({
    mutationFn: () =>
      generateOutfits({
        season: season || undefined,
        occasion: occasion || undefined,
      }),
    onSuccess: (data) => setResults(data.outfits ?? []),
  });

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <h2 className="font-semibold text-gray-900 mb-4">Generate Outfits</h2>
        <div className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">
              Season
            </label>
            <select
              value={season}
              onChange={(e) => setSeason(e.target.value)}
              className="rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="">Any</option>
              <option>Spring</option>
              <option>Summer</option>
              <option>Autumn</option>
              <option>Winter</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">
              Occasion
            </label>
            <select
              value={occasion}
              onChange={(e) => setOccasion(e.target.value)}
              className="rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="">Any</option>
              <option>Casual</option>
              <option>Smart Casual</option>
              <option>Semi-Formal</option>
              <option>Formal</option>
            </select>
          </div>
          <button
            onClick={() => gen.mutate()}
            disabled={gen.isPending}
            className="flex items-center gap-1.5 bg-indigo-600 text-white rounded-lg px-4 py-2 text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
          >
            <Sparkles className="w-4 h-4" />
            {gen.isPending ? "Generating..." : "Generate"}
          </button>
        </div>

        {gen.isError && (
          <div className="mt-4 bg-red-50 text-red-600 text-sm rounded-lg px-3 py-2">
            Failed to generate outfits
          </div>
        )}

        {results && (
          <div className="mt-6 space-y-3">
            <h3 className="text-sm font-medium text-gray-700">Results</h3>
            {results.length === 0 ? (
              <p className="text-sm text-gray-400">
                No outfits could be generated. Add more items to your wardrobe.
              </p>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {results.map((outfit, i) => (
                  <div
                    key={i}
                    className="border border-gray-200 rounded-lg p-3 hover:shadow-sm transition-shadow"
                  >
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-medium text-gray-500">
                        Outfit #{i + 1}
                      </span>
                      <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full">
                        Score: {outfit.score?.toFixed(1)}
                      </span>
                    </div>
                    <div className="space-y-1">
                      {outfit.items.map((item) => (
                        <div
                          key={item.id}
                          className="text-sm text-gray-700 flex items-center gap-2"
                        >
                          <span className="w-2 h-2 rounded-full bg-indigo-400" />
                          {item.color} - {item.occasion}
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      <div>
        <h2 className="font-semibold text-gray-900 mb-4">Saved Outfits</h2>
        {isLoading ? (
          <div className="text-center py-12 text-gray-400">Loading...</div>
        ) : outfits?.length ? (
          <div className="space-y-2">
            {outfits.map((outfit) => (
              <Link
                key={outfit.id}
                to={`/outfits/${outfit.id}`}
                className="block bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center justify-between">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {outfit.items
                        .map((i) => `${i.color}`)
                        .join(", ")}
                    </p>
                    <p className="text-xs text-gray-500 mt-0.5">
                      {outfit.items.map((i) => i.occasion).filter((v, i, a) => a.indexOf(v) === i).join(", ")}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 ml-3">
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full ${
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
                      <span className="text-xs text-gray-400">
                        {outfit.score.toFixed(1)}
                      </span>
                    )}
                  </div>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="text-center py-12">
            <p className="text-gray-400 mb-3">No saved outfits yet.</p>
            <p className="text-sm text-gray-400">
              Generate outfits above and they will appear here.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
