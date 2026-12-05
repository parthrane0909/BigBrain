import { createRouter, createWebHistory } from "vue-router";
import LibraryView from "@/views/LibraryView.vue";
import NotebookWorkspaceView from "@/views/NotebookWorkspaceView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "library", component: LibraryView },
    { path: "/notebooks/:id", name: "notebook", component: NotebookWorkspaceView, props: true },
    { path: "/folders/:id", name: "folder", component: () => import("@/views/FolderView.vue"), props: true },
    { path: "/notebooks/:id/source/:sourceId", name: "reader", component: () => import("@/views/DocumentReaderView.vue"), props: true },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});

export default router;
