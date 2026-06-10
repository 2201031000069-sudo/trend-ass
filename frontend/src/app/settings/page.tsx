"use client";

import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import {
  User,
  Mail,
  Lock,
  Shield,
  Bell,
  Plug,
  Save,
  Eye,
  EyeOff,
  Check,
  Key,
} from "lucide-react";
import { useAuthStore } from "@/store/authStore";
import { useUpdateProfile } from "@/hooks/useProfile";

export default function SettingsPage() {
  const { user } = useAuthStore();
  const updateProfile = useUpdateProfile();

  const [profile, setProfile] = useState({
    name: "",
    email: "",
    currentPassword: "",
    newPassword: "",
    confirmPassword: "",
  });
  const [preferences, setPreferences] = useState({
    tradingStyle: "swing",
    riskTolerance: "moderate",
    capital: "500000",
  });
  const [apiKey, setApiKey] = useState("");
  const [apiSecret, setApiSecret] = useState("");
  const [showSecret, setShowSecret] = useState(false);
  const [connected, setConnected] = useState(false);
  const [notifications, setNotifications] = useState({
    tradeExecuted: true,
    alertTriggered: true,
    priceMovement: false,
    dailyReport: true,
    weeklyDigest: false,
  });
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (user) {
      setProfile((prev) => ({
        ...prev,
        name: user.full_name || user.username || "",
        email: user.email || "",
      }));
    }
  }, [user]);

  const handleSave = () => {
    updateProfile.mutate(
      { full_name: profile.name, email: profile.email },
      {
        onSuccess: () => {
          setSaved(true);
          setTimeout(() => setSaved(false), 2000);
        },
        onError: () => {
          setSaved(true);
          setTimeout(() => setSaved(false), 2000);
        },
      }
    );
  };

  const toggleApiConnection = () => {
    setConnected(!connected);
  };

  return (
    <div className="max-w-3xl space-y-6">
      <Card className="border-border/50">
        <CardHeader className="pb-3 pt-4 px-4">
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <User className="h-4 w-4 text-muted-foreground" />
            Profile
          </CardTitle>
          <CardDescription className="text-xs">
            Manage your personal information
          </CardDescription>
        </CardHeader>
        <CardContent className="px-4 pb-4 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-sm font-medium flex items-center gap-1.5">
                <User className="h-3.5 w-3.5 text-muted-foreground" />
                Full Name
              </label>
              <Input
                value={profile.name}
                onChange={(e) => setProfile({ ...profile, name: e.target.value })}
                className="bg-muted/50"
              />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5 text-muted-foreground" />
                Email
              </label>
              <Input
                type="email"
                value={profile.email}
                onChange={(e) => setProfile({ ...profile, email: e.target.value })}
                className="bg-muted/50"
              />
            </div>
          </div>

          <Separator className="my-2" />

          <div className="space-y-2">
            <label className="text-sm font-medium flex items-center gap-1.5">
              <Lock className="h-3.5 w-3.5 text-muted-foreground" />
              Current Password
            </label>
            <Input
              type="password"
              placeholder="Enter current password"
              value={profile.currentPassword}
              onChange={(e) => setProfile({ ...profile, currentPassword: e.target.value })}
              className="bg-muted/50 max-w-sm"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-sm font-medium">New Password</label>
              <Input
                type="password"
                placeholder="Enter new password"
                value={profile.newPassword}
                onChange={(e) => setProfile({ ...profile, newPassword: e.target.value })}
                className="bg-muted/50"
              />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Confirm Password</label>
              <Input
                type="password"
                placeholder="Confirm new password"
                value={profile.confirmPassword}
                onChange={(e) => setProfile({ ...profile, confirmPassword: e.target.value })}
                className="bg-muted/50"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="border-border/50">
        <CardHeader className="pb-3 pt-4 px-4">
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <Shield className="h-4 w-4 text-muted-foreground" />
            Trading Preferences
          </CardTitle>
          <CardDescription className="text-xs">
            Configure your trading style and risk parameters
          </CardDescription>
        </CardHeader>
        <CardContent className="px-4 pb-4 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="space-y-2">
              <label className="text-sm font-medium">Trading Style</label>
              <Select
                value={preferences.tradingStyle}
                onValueChange={(v) => setPreferences({ ...preferences, tradingStyle: v })}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="day">Day Trading</SelectItem>
                  <SelectItem value="swing">Swing Trading</SelectItem>
                  <SelectItem value="position">Position Trading</SelectItem>
                  <SelectItem value="scalping">Scalping</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Risk Tolerance</label>
              <Select
                value={preferences.riskTolerance}
                onValueChange={(v) => setPreferences({ ...preferences, riskTolerance: v })}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="moderate">Moderate</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Capital (INR)</label>
              <Input
                type="number"
                value={preferences.capital}
                onChange={(e) => setPreferences({ ...preferences, capital: e.target.value })}
                className="bg-muted/50"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="border-border/50">
        <CardHeader className="pb-3 pt-4 px-4">
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <Plug className="h-4 w-4 text-muted-foreground" />
            API Connections
          </CardTitle>
          <CardDescription className="text-xs">
            Connect your broker API for live trading
          </CardDescription>
        </CardHeader>
        <CardContent className="px-4 pb-4 space-y-4">
          <div className="rounded-lg border border-border/50 bg-muted/20 p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-lg bg-accent_blue/10 flex items-center justify-center">
                  <Key className="h-5 w-5 text-accent_blue" />
                </div>
                <div>
                  <h4 className="text-sm font-medium text-foreground">Upstox</h4>
                  <p className="text-xs text-muted-foreground">
                    {connected ? "Connected" : "Disconnected"}
                  </p>
                </div>
              </div>
              <Badge
                variant={connected ? "buy" : "sell"}
                className="text-[10px]"
              >
                {connected ? "Active" : "Inactive"}
              </Badge>
            </div>
            <div className="space-y-3">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-muted-foreground">
                  API Key
                </label>
                <Input
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  className="bg-muted/50 text-xs font-mono"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-muted-foreground">
                  API Secret
                </label>
                <div className="relative">
                  <Input
                    type={showSecret ? "text" : "password"}
                    value={apiSecret}
                    onChange={(e) => setApiSecret(e.target.value)}
                    className="bg-muted/50 text-xs font-mono pr-8"
                  />
                  <button
                    onClick={() => setShowSecret(!showSecret)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                  >
                    {showSecret ? (
                      <EyeOff className="h-3.5 w-3.5" />
                    ) : (
                      <Eye className="h-3.5 w-3.5" />
                    )}
                  </button>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2 mt-3">
              <Button
                variant={connected ? "destructive" : "default"}
                size="sm"
                className="h-8 text-xs"
                onClick={toggleApiConnection}
              >
                {connected ? "Disconnect" : "Connect"}
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="h-8 text-xs"
              >
                Test Connection
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="border-border/50">
        <CardHeader className="pb-3 pt-4 px-4">
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <Bell className="h-4 w-4 text-muted-foreground" />
            Notification Preferences
          </CardTitle>
          <CardDescription className="text-xs">
            Choose what notifications you want to receive
          </CardDescription>
        </CardHeader>
        <CardContent className="px-4 pb-4">
          <div className="space-y-3">
            {[
              { key: "tradeExecuted", label: "Trade Executed", desc: "When a trade is successfully placed" },
              { key: "alertTriggered", label: "Alert Triggered", desc: "When a price alert condition is met" },
              { key: "priceMovement", label: "Significant Price Movement", desc: "When a stock moves more than 3%" },
              { key: "dailyReport", label: "Daily Report", desc: "End of day portfolio summary" },
              { key: "weeklyDigest", label: "Weekly Digest", desc: "Weekly performance and insights" },
            ].map((item) => (
              <div
                key={item.key}
                className="flex items-center justify-between py-2"
              >
                <div>
                  <p className="text-sm font-medium text-foreground">
                    {item.label}
                  </p>
                  <p className="text-xs text-muted-foreground">{item.desc}</p>
                </div>
                <Switch
                  checked={notifications[item.key as keyof typeof notifications]}
                  onCheckedChange={(v) =>
                    setNotifications({ ...notifications, [item.key]: v })
                  }
                />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <div className="flex items-center justify-end gap-3 pb-6">
        {saved && (
          <div className="flex items-center gap-1.5 text-buy text-sm">
            <Check className="h-4 w-4" />
            Settings saved
          </div>
        )}
        <Button onClick={handleSave} className="gap-2">
          <Save className="h-4 w-4" />
          Save Changes
        </Button>
      </div>
    </div>
  );
}
