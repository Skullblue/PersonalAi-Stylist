import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getSettings, updateSettings } from "../api/profile";

export default function Settings() {
  const qc = useQueryClient();
  const { data: settings, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: getSettings,
  });

  const [form, setForm] = useState({
    repeat_avoidance_days: 7,
    weight_learning_threshold: 0.1,
    weight_learning_window_days: 30,
  });

  useEffect(() => {
    if (settings) {
      setForm({
        repeat_avoidance_days: settings.repeat_avoidance_days ?? 7,
        weight_learning_threshold: settings.weight_learning_threshold ?? 0.1,
        weight_learning_window_days: settings.weight_learning_window_days ?? 30,
      });
    }
  }, [settings]);

  const save = useMutation({
    mutationFn: () => updateSettings(form),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["settings"] });
    },
  });

  if (isLoading)
    return <div className="text-center py-12 text-gray-400">Loading...</div>;

  return (
    <div className="max-w-2xl mx-auto">
      <h2 className="text-xl font-semibold text-gray-900 mb-6">Settings</h2>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
        className="bg-white rounded-xl border border-gray-200 p-6 space-y-4"
      >
        {save.isSuccess && (
          <div className="bg-green-50 text-green-600 text-sm rounded-lg px-3 py-2">
            Settings saved!
          </div>
        )}
        {save.isError && (
          <div className="bg-red-50 text-red-600 text-sm rounded-lg px-3 py-2">
            Failed to save settings
          </div>
        )}

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Repeat Avoidance (days)
          </label>
          <p className="text-xs text-gray-400 mb-2">
            How many days before suggesting an item again
          </p>
          <input
            type="number"
            min={1}
            max={90}
            value={form.repeat_avoidance_days}
            onChange={(e) =>
              setForm({
                ...form,
                repeat_avoidance_days: Number(e.target.value),
              })
            }
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Learning Threshold
          </label>
          <p className="text-xs text-gray-400 mb-2">
            Minimum feedback volume before weight adjustment
          </p>
          <input
            type="number"
            step={0.01}
            min={0}
            max={1}
            value={form.weight_learning_threshold}
            onChange={(e) =>
              setForm({
                ...form,
                weight_learning_threshold: Number(e.target.value),
              })
            }
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Learning Window (days)
          </label>
          <p className="text-xs text-gray-400 mb-2">
            How far back to consider feedback
          </p>
          <input
            type="number"
            min={1}
            max={365}
            value={form.weight_learning_window_days}
            onChange={(e) =>
              setForm({
                ...form,
                weight_learning_window_days: Number(e.target.value),
              })
            }
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="pt-2">
          <button
            type="submit"
            disabled={save.isPending}
            className="bg-indigo-600 text-white rounded-lg px-6 py-2 text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
          >
            {save.isPending ? "Saving..." : "Save Settings"}
          </button>
        </div>
      </form>
    </div>
  );
}
