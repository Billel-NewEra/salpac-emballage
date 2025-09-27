// ==========================
//  DataTables Init
// ==========================

document.addEventListener("DOMContentLoaded", () => {
  // Commandes
  const ordersTable = document.querySelector("#ordersTable");
  if (ordersTable) {
    new DataTable(ordersTable, {
      pageLength: 10,
      lengthChange: false,
      ordering: true,
      language: {
        url: "https://cdn.datatables.net/plug-ins/1.13.6/i18n/fr-FR.json"
      }
    });
  }

  // Livraisons
  const deliveriesTable = document.querySelector("#deliveriesTable");
  if (deliveriesTable) {
    new DataTable(deliveriesTable, {
      pageLength: 10,
      lengthChange: false,
      ordering: true,
      language: {
        url: "https://cdn.datatables.net/plug-ins/1.13.6/i18n/fr-FR.json"
      }
    });
  }

  // Clients
  const clientsTable = document.querySelector("#clientsTable");
  if (clientsTable) {
    new DataTable(clientsTable, {
      pageLength: 10,
      lengthChange: false,
      ordering: true,
      language: {
        url: "https://cdn.datatables.net/plug-ins/1.13.6/i18n/fr-FR.json"
      }
    });
  }
});
