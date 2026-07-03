import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams, useNavigate } from "react-router-dom";
import {
  getWardrobeItem,
  updateWardrobeItem,
  deleteWardrobeItem,
  uploadWardrobeImage,
} from "../../api/wardrobe";
import { listCategories } from "../../api/categories";

export default function WardrobeDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const itemId = Number(id);

  const { data: item, isLoading } = useQuery({
    queryKey: ["wardrobe", itemId],
    queryFn: () => getWardrobeItem(itemId),
    enabled: !!itemId,
  });

  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: listCategories,
  });

  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState<Record<string, string | number>>({});
  const [uploading, setUploading] = useState(false);

  const update = useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      updateWardrobeItem(itemId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["wardrobe", itemId] });
      setEditing(false);
    },
  });

  const del = useMutation({
    mutationFn: () => deleteWardrobeItem(itemId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["wardrobe"] });
      navigate("/wardrobe");
    },
  });

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      await uploadWardrobeImage(itemId, file);
      qc.invalidateQueries({ queryKey: ["wardrobe", itemId] });
    } finally {
      setUploading(false);
    }
  };

  if (isLoading) return <div className="text-center py-12 text-gray-400">Loading...</div>;
  if (!item) return <div className="text-center py-12 text-gray-400">Item not found</div>;

  const startEdit = () => {
    setForm({
      category_id: item.category_id,
      color: item.color,
      season: item.season,
      occasion: item.occasion,
      brand: item.brand || "",
      fit: item.fit || "",
      fabric: item.fabric || "",
      pattern: item.pattern || "",
      condition_status: item.condition_status,
      favorite_level: item.favorite_level || 0,
      material: item.material || "",
    });
    setEditing(true);
  };

  const handleSave = () => {
    const data: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(form)) {
      const orig = (item as unknown as Record<string, unknown>)[k];
      if (v !== "" && v !== 0 && v !== orig) {
        data[k] = v;
      }
    }
    if (Object.keys(data).length) update.mutate(data);
    else setEditing(false);
  };

  return (
    <div className="max-w-2xl mx-auto">
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        <div className="h-48 bg-gray-100 flex items-center justify-center">
          {item.image_path ? (
            <img
              src={item.image_path}
              alt={item.color}
              className="w-full h-full object-cover"
            />
          ) : (
            <label className="cursor-pointer text-center p-6">
              <div className="text-4xl text-gray-300 mb-2">+</div>
              <p className="text-sm text-gray-400">
                {uploading ? "Uploading..." : "Upload Image"}
              </p>
              <input
                type="file"
                accept="image/*"
                className="hidden"
                onChange={handleImageUpload}
                disabled={uploading}
              />
            </label>
          )}
        </div>

        <div className="p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-semibold text-gray-900">
              {item.color} Item
            </h2>
            <div className="flex gap-2">
              {editing ? (
                <>
                  <button
                    onClick={handleSave}
                    className="bg-indigo-600 text-white rounded-lg px-4 py-1.5 text-sm font-medium hover:bg-indigo-700"
                  >
                    Save
                  </button>
                  <button
                    onClick={() => setEditing(false)}
                    className="border border-gray-300 text-gray-700 rounded-lg px-4 py-1.5 text-sm hover:bg-gray-50"
                  >
                    Cancel
                  </button>
                </>
              ) : (
                <>
                  <button
                    onClick={startEdit}
                    className="border border-gray-300 text-gray-700 rounded-lg px-4 py-1.5 text-sm hover:bg-gray-50"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => {
                      if (confirm("Delete this item?")) del.mutate();
                    }}
                    className="border border-red-300 text-red-600 rounded-lg px-4 py-1.5 text-sm hover:bg-red-50"
                  >
                    Delete
                  </button>
                </>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 text-sm">
            <Row label="Category">
              {editing ? (
                <select
                  value={form.category_id}
                  onChange={(e) =>
                    setForm({ ...form, category_id: Number(e.target.value) })
                  }
                  className="w-full rounded border border-gray-300 px-2 py-1 text-sm"
                >
                  {categories?.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              ) : (
                categories?.find((c) => c.id === item.category_id)?.name || item.category_id
              )}
            </Row>
            <Row label="Color">
              {editing ? (
                <input
                  value={form.color}
                  onChange={(e) => setForm({ ...form, color: e.target.value })}
                  className="w-full rounded border border-gray-300 px-2 py-1 text-sm"
                />
              ) : (
                item.color
              )}
            </Row>
            <Row label="Season">
              {editing ? (
                <select
                  value={form.season}
                  onChange={(e) => setForm({ ...form, season: e.target.value })}
                  className="w-full rounded border border-gray-300 px-2 py-1 text-sm"
                >
                  {["Spring", "Summer", "Autumn", "Winter", "All-Season"].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              ) : (
                item.season
              )}
            </Row>
            <Row label="Occasion">
              {editing ? (
                <input
                  value={form.occasion}
                  onChange={(e) => setForm({ ...form, occasion: e.target.value })}
                  className="w-full rounded border border-gray-300 px-2 py-1 text-sm"
                />
              ) : (
                item.occasion
              )}
            </Row>
            <Row label="Brand">{item.brand || "—"}</Row>
            <Row label="Fit">{item.fit || "—"}</Row>
            <Row label="Fabric">{item.fabric || "—"}</Row>
            <Row label="Pattern">{item.pattern || "—"}</Row>
            <Row label="Condition">{item.condition_status}</Row>
            <Row label="Favorite">
              {item.favorite_level ? "★".repeat(item.favorite_level) : "—"}
            </Row>
          </div>

          {item.tags?.length ? (
            <div className="mt-4 flex flex-wrap gap-1.5">
              {item.tags.map((tag: string) => (
                <span
                  key={tag}
                  className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full"
                >
                  {tag}
                </span>
              ))}
            </div>
          ) : null}

          {item.vision_data && (
            <div className="mt-4 p-3 bg-gray-50 rounded-lg">
              <p className="text-xs font-medium text-gray-500 mb-1">
                Vision Analysis
              </p>
              <pre className="text-xs text-gray-600 whitespace-pre-wrap">
                {JSON.stringify(item.vision_data, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function Row({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <span className="text-gray-500">{label}</span>
      <div className="text-gray-900 mt-0.5">{children}</div>
    </div>
  );
}
