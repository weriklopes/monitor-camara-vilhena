self.addEventListener("install", (event) => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(clients.claim());
});

// Recebe notificações push (quando integrado a um serviço de push)
self.addEventListener("push", (event) => {
  const data = event.data ? event.data.json() : {
    title: "Monitor da Câmara de Vilhena",
    body: "Há novas atualizações publicadas na Câmara!"
  };

  event.waitUntil(
    self.registration.showNotification(data.title, {
      body: data.body,
      icon: "https://cdn-icons-png.flaticon.com/512/921/921347.png",
      vibrate: [200, 100, 200]
    })
  );
});