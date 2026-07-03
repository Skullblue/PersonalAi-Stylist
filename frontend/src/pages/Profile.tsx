import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getProfile, updateProfile } from "../api/profile";

export default function Profile() {
  const qc = useQueryClient();
  const { data: profile, isLoading } = useQuery({
    queryKey: ["profile"],
    queryFn: getProfile,
  });

  const [form, setForm] = useState({
    preferred_fits: "",
    colors_to_avoid: "",
    budget_preference: "",
    lifestyle: "",
    profession: "",
    weather_preference: "",
    confidence_level: 5,
    fashion_goals: "",
  });

  useEffect(() => {
    if (profile) {
      setForm({
        preferred_fits: profile.preferred_fits?.join(", ") || "",
        colors_to_avoid: profile.colors_to_avoid?.join(", ") || "",
        budget_preference: profile.budget_preference || "",
        lifestyle: profile.lifestyle || "",
        profession: profile.profession || "",
        weather_preference: profile.weather_preference || "",
        confidence_level: profile.confidence_level ?? 5,
        fashion_goals: profile.fashion_goals?.join(", ") || "",
      });
    }
  }, [profile]);

  const save = useMutation({
    mutationFn: () =>
      updateProfile({
        preferred_fits: form.preferred_fits
          ? form.preferred_fits.split(",").map((s) => s.trim()).filter(Boolean)
          : undefined,
        colors_to_avoid: form.colors_to_avoid
          ? form.colors_to_avoid.split(",").map((s) => s.trim()).filter(Boolean)
          : undefined,
        budget_preference: form.budget_preference || undefined,
        lifestyle: form.lifestyle || undefined,
        profession: form.profession || undefined,
        weather_preference: form.weather_preference || undefined,
        confidence_level: form.confidence_level,
        fashion_goals: form.fashion_goals
          ? form.fashion_goals.split(",").map((s) => s.trim()).filter(Boolean)
          : undefined,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["profile"] });
    },
  });

  if (isLoading)
    return <div className="text-center py-12 text-gray-400">Loading...</div>;

  return (
    <div className="max-w-2xl mx-auto">
      <h2 className="text-xl font-semibold text-gray-900 mb-6">
        Style Profile
      </h2>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
        className="bg-white rounded-xl border border-gray-200 p-6 space-y-4"
      >
        {save.isSuccess && (
          <div className="bg-green-50 text-green-600 text-sm rounded-lg px-3 py-2">
            Profile updated!
          </div>
        )}
        {save.isError && (
          <div className="bg-red-50 text-red-600 text-sm rounded-lg px-3 py-2">
            Failed to update profile
          </div>
        )}

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Preferred Fits
            </label>
            <input
              value={form.preferred_fits}
              onChange={(e) =>
                setForm({ ...form, preferred_fits: e.target.value })
              }
              placeholder="e.g. Slim, Regular"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Colors to Avoid
            </label>
            <input
              value={form.colors_to_avoid}
              onChange={(e) =>
                setForm({ ...form, colors_to_avoid: e.target.value })
              }
              placeholder="e.g. Red, Orange"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Budget Preference
            </label>
            <select
              value={form.budget_preference}
              onChange={(e) =>
                setForm({ ...form, budget_preference: e.target.value })
              }
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="">Select...</option>
              <option>Budget-friendly</option>
              <option>Mid-range</option>
              <option>Premium</option>
              <option>Luxury</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Confidence Level (1-10)
            </label>
            <input
              type="number"
              min={1}
              max={10}
              value={form.confidence_level}
              onChange={(e) =>
                setForm({
                  ...form,
                  confidence_level: Number(e.target.value),
                })
              }
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Lifestyle
            </label>
            <select
              value={form.lifestyle}
              onChange={(e) =>
                setForm({ ...form, lifestyle: e.target.value })
              }
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="">Select...</option>
              <option>Active / Athletic</option>
              <option>Casual / Relaxed</option>
              <option>Professional / Office</option>
              <option>Creative / Artistic</option>
              <option>Social / Nightlife</option>
              <option>Minimalist</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Profession
            </label>
            <input
              value={form.profession}
              onChange={(e) =>
                setForm({ ...form, profession: e.target.value })
              }
              placeholder="e.g. Software Engineer"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Weather Preference
            </label>
            <select
              value={form.weather_preference}
              onChange={(e) =>
                setForm({ ...form, weather_preference: e.target.value })
              }
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="">Select...</option>
              <option>Hot / Tropical</option>
              <option>Warm / Temperate</option>
              <option>Cool / Mild</option>
              <option>Cold / Winter</option>
              <option>All-Weather</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Fashion Goals
            </label>
            <input
              value={form.fashion_goals}
              onChange={(e) =>
                setForm({ ...form, fashion_goals: e.target.value })
              }
              placeholder="e.g. Build capsule wardrobe"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div className="pt-2">
          <button
            type="submit"
            disabled={save.isPending}
            className="bg-indigo-600 text-white rounded-lg px-6 py-2 text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
          >
            {save.isPending ? "Saving..." : "Save Profile"}
          </button>
        </div>
      </form>
    </div>
  );
}
