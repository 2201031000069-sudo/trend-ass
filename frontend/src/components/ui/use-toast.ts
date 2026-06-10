import * as React from "react";

type ToastVariant = "default" | "destructive" | "success";

interface ToastOptions {
  title: string;
  description?: string;
  variant?: ToastVariant;
  duration?: number;
}

interface ToastState extends ToastOptions {
  id: string;
  visible: boolean;
}

type ToastListener = (toast: ToastState) => void;

let toastId = 0;
let listeners: ToastListener[] = [];

function notifyListeners(toast: ToastState) {
  listeners.forEach((listener) => listener(toast));
}

export function toast(options: ToastOptions) {
  const id = String(++toastId);
  const newToast: ToastState = {
    ...options,
    id,
    visible: true,
    variant: options.variant || "default",
    duration: options.duration || 5000,
  };
  notifyListeners(newToast);
  return id;
}

export function subscribeToToasts(listener: ToastListener) {
  listeners.push(listener);
  return () => {
    listeners = listeners.filter((l) => l !== listener);
  };
}

export function useToast() {
  const [toasts, setToasts] = React.useState<ToastState[]>([]);

  React.useEffect(() => {
    const unsubscribe = subscribeToToasts((newToast) => {
      setToasts((prev) => [...prev, newToast]);
      setTimeout(() => {
        setToasts((prev) =>
          prev.map((t) =>
            t.id === newToast.id ? { ...t, visible: false } : t
          )
        );
        setTimeout(() => {
          setToasts((prev) => prev.filter((t) => t.id !== newToast.id));
        }, 300);
      }, newToast.duration || 5000);
    });
    return unsubscribe;
  }, []);

  return { toasts, toast };
}
