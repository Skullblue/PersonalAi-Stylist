import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Shirt, Sparkles, MessageCircle, ArrowRight } from "lucide-react";
import { listWardrobe } from "../api/wardrobe";
import { listOutfits } from "../api/outfits";
import { listChatHistory } from "../api/chat";

export default function Dashboard() {
  const { data: wardrobe } = useQuery({
    queryKey: ["wardrobe", "dashboard"],
    queryFn: () => listWardrobe({ page_size: 5 }),
  });

  const { data: outfits } = useQuery({
    queryKey: ["outfits", "dashboard"],
    queryFn: () => listOutfits(),
  });

  const { data: chat } = useQuery({
    queryKey: ["chat", "dashboard"],
    queryFn: () => listChatHistory({ page_size: 1 }),
  });

  const stats = [
    {
      label: "Wardrobe Items",
      value: wardrobe?.total ?? 0,
      icon: Shirt,
      color: "bg-blue-500",
      link: "/wardrobe",
    },
    {
      label: "Outfits",
      value: outfits?.length ?? 0,
      icon: Sparkles,
      color: "bg-purple-500",
      link: "/outfits",
    },
    {
      label: "Chat Messages",
      value: chat?.total ?? 0,
      icon: MessageCircle,
      color: "bg-green-500",
      link: "/chat",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {stats.map((s) => (
          <Link
            key={s.label}
            to={s.link}
            className="bg-white rounded-xl border border-gray-200 p-5 hover:shadow-md transition-shadow"
          >
            <div className="flex items-center gap-3">
              <div className={`${s.color} p-2.5 rounded-lg`}>
                <s.icon className="w-5 h-5 text-white" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">{s.value}</p>
                <p className="text-sm text-gray-500">{s.label}</p>
              </div>
            </div>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900">Recent Items</h2>
            <Link
              to="/wardrobe"
              className="text-sm text-indigo-600 hover:underline flex items-center gap-1"
            >
              View all <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          {wardrobe?.items?.length ? (
            <div className="space-y-2">
              {wardrobe.items.map((item) => (
                <Link
                  key={item.id}
                  to={`/wardrobe/${item.id}`}
                  className="flex items-center gap-3 p-2 rounded-lg hover:bg-gray-50"
                >
                  <div className="w-10 h-10 rounded bg-gray-100 flex items-center justify-center text-xs text-gray-400">
                    {item.color[0]}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-900">
                      {item.color} {item.occasion}
                    </p>
                    <p className="text-xs text-gray-500">
                      {item.season} &middot; {item.condition_status}
                    </p>
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-gray-400">No items yet.</p>
          )}
        </div>

        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900">Recent Outfits</h2>
            <Link
              to="/outfits"
              className="text-sm text-indigo-600 hover:underline flex items-center gap-1"
            >
              View all <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          {outfits?.length ? (
            <div className="space-y-2">
              {outfits.slice(0, 5).map((outfit) => (
                <Link
                  key={outfit.id}
                  to={`/outfits/${outfit.id}`}
                  className="flex items-center justify-between p-2 rounded-lg hover:bg-gray-50"
                >
                  <div>
                    <p className="text-sm font-medium text-gray-900">
                      {outfit.items
                        .map((i) => `${i.color} ${i.category_id}`)
                        .join(", ")}
                    </p>
                    <p className="text-xs text-gray-500">
                      {outfit.status} &middot; {outfit.score ?? "unscored"}
                    </p>
                  </div>
                  <span
                    className={`text-xs px-2 py-0.5 rounded-full ${
                      outfit.status === "worn"
                        ? "bg-green-100 text-green-700"
                        : "bg-yellow-100 text-yellow-700"
                    }`}
                  >
                    {outfit.status}
                  </span>
                </Link>
              ))}
            </div>
          ) : (
            <div className="text-center py-6">
              <p className="text-sm text-gray-400 mb-3">
                No outfits yet. Generate some!
              </p>
              <Link
                to="/outfits"
                className="inline-flex items-center gap-1 text-sm text-indigo-600 hover:underline"
              >
                Generate Outfits <ArrowRight className="w-3 h-3" />
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
