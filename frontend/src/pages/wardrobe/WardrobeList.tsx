import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Plus, Search, Trash2 } from "lucide-react";
import {
  listWardrobe,
  deleteWardrobeItem,
} from "../../api/wardrobe";
import { listCategories } from "../../api/categories";
import type { WardrobeItem } from "../../types";

export default function WardrobeList() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [season, setSeason] = useState("");
  const [occasion, setOccasion] = useState("");
  const [categoryId, setCategoryId] = useState<number | "">("");
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["wardrobe", page, search, season, occasion, categoryId],
    queryFn: () =>
      listWardrobe({
        page,
        page_size: 12,
        search: search || undefined,
        season: season || undefined,
        occasion: occasion || undefined,
        category_id: categoryId || undefined,
      }),
  });

  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: listCategories,
  });

  const del = useMutation({
    mutationFn: deleteWardrobeItem,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["wardrobe"] }),
  });

  const totalPages = data ? Math.ceil(data.total / data.page_size) : 0;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3 flex-1">
          <div className="relative flex-1 max-w-xs">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search..."
              className="w-full pl-9 pr-3 py-2 rounded-lg border border-gray-300 text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
            />
          </div>
          <select
            value={season}
            onChange={(e) => {
              setSeason(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Seasons</option>
            <option>Spring</option>
            <option>Summer</option>
            <option>Autumn</option>
            <option>Winter</option>
            <option>All-Season</option>
          </select>
          <select
            value={occasion}
            onChange={(e) => {
              setOccasion(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Occasions</option>
            <option>Casual</option>
            <option>Smart Casual</option>
            <option>Semi-Formal</option>
            <option>Formal</option>
          </select>
          <select
            value={categoryId}
            onChange={(e) => {
              setCategoryId(e.target.value ? Number(e.target.value) : "");
              setPage(1);
            }}
            className="rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">All Categories</option>
            {categories?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
        <Link
          to="/wardrobe/new"
          className="flex items-center gap-1.5 bg-indigo-600 text-white rounded-lg px-4 py-2 text-sm font-medium hover:bg-indigo-700"
        >
          <Plus className="w-4 h-4" />
          Add Item
        </Link>
      </div>

      {isLoading ? (
        <div className="text-center py-12 text-gray-400">Loading...</div>
      ) : data?.items?.length ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {data.items.map((item: WardrobeItem) => (
            <div
              key={item.id}
              className="bg-white rounded-xl border border-gray-200 overflow-hidden hover:shadow-md transition-shadow"
            >
              <Link to={`/wardrobe/${item.id}`}>
                <div className="h-32 bg-gray-100 flex items-center justify-center text-gray-400 text-sm">
                  {item.image_path ? (
                    <img
                      src={item.image_path}
                      alt={item.color}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="text-center">
                      <div className="text-3xl mb-1">
                        {item.color.charAt(0).toUpperCase()}
                      </div>
                      <div>No Image</div>
                    </div>
                  )}
                </div>
                <div className="p-3">
                  <h3 className="font-medium text-sm text-gray-900 truncate">
                    {item.color} {item.brand ? `- ${item.brand}` : ""}
                  </h3>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {item.season} &middot; {item.occasion}
                  </p>
                  <div className="flex items-center gap-2 mt-2">
                    <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
                      {item.condition_status}
                    </span>
                    {item.favorite_level && (
                      <span className="text-xs text-yellow-600">
                        {"★".repeat(item.favorite_level)}
                      </span>
                    )}
                  </div>
                </div>
              </Link>
              <div className="px-3 pb-3">
                <button
                  onClick={() => {
                    if (confirm("Delete this item?")) del.mutate(item.id);
                  }}
                  className="text-xs text-red-500 hover:text-red-700 flex items-center gap-1"
                >
                  <Trash2 className="w-3 h-3" /> Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-12">
          <p className="text-gray-400 mb-4">Your wardrobe is empty</p>
          <Link
            to="/wardrobe/new"
            className="inline-flex items-center gap-1.5 bg-indigo-600 text-white rounded-lg px-4 py-2 text-sm font-medium hover:bg-indigo-700"
          >
            <Plus className="w-4 h-4" />
            Add Your First Item
          </Link>
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex justify-center gap-2">
          {Array.from({ length: totalPages }, (_, i) => i + 1).map((p) => (
            <button
              key={p}
              onClick={() => setPage(p)}
              className={`px-3 py-1.5 rounded-lg text-sm ${
                p === page
                  ? "bg-indigo-600 text-white"
                  : "bg-white border border-gray-300 text-gray-600 hover:bg-gray-50"
              }`}
            >
              {p}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
