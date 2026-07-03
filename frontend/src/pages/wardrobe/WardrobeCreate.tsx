import { useState, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { listCategories } from "../../api/categories";
import { createWardrobeItem, uploadWardrobeImage } from "../../api/wardrobe";
import { validate, type ValidationRules } from "../../lib/validation";

export default function WardrobeCreate() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: listCategories,
  });

  const [form, setForm] = useState({
    category_id: 0,
    color: "",
    season: "All-Season",
    occasion: "Casual",
    fabric: "",
    texture: "",
    fit: "",
    brand: "",
    style: "",
    pattern: "",
    condition_status: "Clean",
    favorite_level: 0,
    material: "",
    tags: "",
  });
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [errors, setErrors] = useState<Partial<Record<string, string>>>({});
  const fileRef = useRef<HTMLInputElement>(null);

  const rules: ValidationRules<typeof form> = {
    category_id: [{ required: true, message: "Category is required" }],
    color: [
      { required: true, message: "Color is required" },
      { minLength: 2, message: "Color must be at least 2 characters" },
    ],
    favorite_level: [
      { min: 0, message: "Minimum is 0" },
      { max: 5, message: "Maximum is 5" },
    ],
  };

  const create = useMutation({
    mutationFn: createWardrobeItem,
    onSuccess: async (data) => {
      if (imageFile) {
        setUploading(true);
        try {
          await uploadWardrobeImage(data.id, imageFile);
        } catch {
          // image upload failed but item was created
        } finally {
          setUploading(false);
        }
      }
      qc.invalidateQueries({ queryKey: ["wardrobe"] });
      navigate(`/wardrobe/${data.id}`);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const fieldErrors = validate(form, rules);
    setErrors(fieldErrors);
    if (Object.keys(fieldErrors).length > 0) return;
    create.mutate({
      ...form,
      category_id: Number(form.category_id),
      favorite_level: form.favorite_level || undefined,
      tags: form.tags
        ? form.tags.split(",").map((t) => t.trim()).filter(Boolean)
        : undefined,
      fabric: form.fabric || undefined,
      texture: form.texture || undefined,
      fit: form.fit || undefined,
      brand: form.brand || undefined,
      style: form.style || undefined,
      pattern: form.pattern || undefined,
      material: form.material || undefined,
    });
  };

  return (
    <div className="max-w-2xl mx-auto">
      <h2 className="text-xl font-semibold text-gray-900 mb-6">
        Add Wardrobe Item
      </h2>
      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-xl border border-gray-200 p-6 space-y-4"
      >
        {create.isError && (
          <div className="bg-red-50 text-red-600 text-sm rounded-lg px-3 py-2">
            {(create.error as { response?: { data?: { detail?: string } } })
              ?.response?.data?.detail || "Failed to create item"}
          </div>
        )}

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Category *
            </label>
            <select
              required
              value={form.category_id}
              onChange={(e) => {
                setForm({ ...form, category_id: Number(e.target.value) });
                setErrors((prev) => ({ ...prev, category_id: "" }));
              }}
              className={`w-full rounded-lg border px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500 ${
                errors.category_id ? "border-red-400" : "border-gray-300"
              }`}
            >
              <option value={0}>Select...</option>
              {categories?.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            {errors.category_id && (
              <p className="text-xs text-red-500 mt-1">{errors.category_id}</p>
            )}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Color *
            </label>
            <input
              required
              value={form.color}
              onChange={(e) => {
                setForm({ ...form, color: e.target.value });
                setErrors((prev) => ({ ...prev, color: "" }));
              }}
              className={`w-full rounded-lg border px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500 ${
                errors.color ? "border-red-400" : "border-gray-300"
              }`}
            />
            {errors.color && (
              <p className="text-xs text-red-500 mt-1">{errors.color}</p>
            )}
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Season
            </label>
            <select
              value={form.season}
              onChange={(e) => setForm({ ...form, season: e.target.value })}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option>Spring</option>
              <option>Summer</option>
              <option>Autumn</option>
              <option>Winter</option>
              <option>All-Season</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Occasion
            </label>
            <select
              value={form.occasion}
              onChange={(e) => setForm({ ...form, occasion: e.target.value })}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option>Casual</option>
              <option>Smart Casual</option>
              <option>Semi-Formal</option>
              <option>Formal</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Brand
            </label>
            <input
              value={form.brand}
              onChange={(e) => setForm({ ...form, brand: e.target.value })}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Fit
            </label>
            <select
              value={form.fit}
              onChange={(e) => setForm({ ...form, fit: e.target.value })}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="">Select...</option>
              <option>Slim</option>
              <option>Regular</option>
              <option>Relaxed</option>
              <option>Oversized</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Fabric
            </label>
            <input
              value={form.fabric}
              onChange={(e) => setForm({ ...form, fabric: e.target.value })}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Pattern
            </label>
            <input
              value={form.pattern}
              onChange={(e) => setForm({ ...form, pattern: e.target.value })}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Condition
            </label>
            <select
              value={form.condition_status}
              onChange={(e) =>
                setForm({ ...form, condition_status: e.target.value })
              }
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option>Clean</option>
              <option>In Laundry</option>
              <option>Needs Repair</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Favorite (1-5)
            </label>
            <input
              type="number"
              min={0}
              max={5}
              value={form.favorite_level}
              onChange={(e) =>
                setForm({ ...form, favorite_level: Number(e.target.value) })
              }
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Image
          </label>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            onChange={(e) => setImageFile(e.target.files?.[0] ?? null)}
            className="w-full text-sm text-gray-500 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Tags (comma-separated)
          </label>
          <input
            value={form.tags}
            onChange={(e) => setForm({ ...form, tags: e.target.value })}
            placeholder="e.g. favorite, summer, striped"
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="flex gap-3 pt-2">
          <button
            type="submit"
            disabled={create.isPending || uploading}
            className="bg-indigo-600 text-white rounded-lg px-6 py-2 text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
          >
            {create.isPending || uploading ? "Saving..." : "Save Item"}
          </button>
          <button
            type="button"
            onClick={() => navigate("/wardrobe")}
            className="border border-gray-300 text-gray-700 rounded-lg px-6 py-2 text-sm font-medium hover:bg-gray-50"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
