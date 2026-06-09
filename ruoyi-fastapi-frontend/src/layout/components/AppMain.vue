<template>
    <section
        :class="[
            'app-main',
            {
                'is-production-drive': route.name === 'ProductionDrive',
                'is-scheduling-module': isSchedulingModule,
                'is-exception-center': isExceptionCenter,
            },
        ]"
    >
        <router-view v-slot="{ Component, route }">
            <transition name="fade-transform" mode="out-in">
                <keep-alive :include="tagsViewStore.cachedViews">
                    <component
                        v-if="!route.meta.link"
                        :is="Component"
                        :key="route.path"
                    />
                </keep-alive>
            </transition>
        </router-view>
        <iframe-toggle />
        <copyright v-if="showCopyright" />
    </section>
</template>

<script setup>
import copyright from "./Copyright/index";
import iframeToggle from "./IframeToggle/index";
import useTagsViewStore from "@/store/modules/tagsView";

const route = useRoute();
const tagsViewStore = useTagsViewStore();
const isSchedulingModule = computed(
    () =>
        route.path === "/scheduling/dashboard" ||
        route.path.startsWith("/scheduling/cockpit/") ||
        route.path.startsWith("/scheduling/ai/") ||
        route.path.startsWith("/scheduling/center/") ||
        route.path.startsWith("/scheduling/planning/") ||
        route.path.startsWith("/scheduling/project/") ||
        route.path.startsWith("/scheduling/execution/") ||
        route.path.startsWith("/scheduling/production/") ||
        route.path.startsWith("/scheduling/assets/") ||
        route.path.startsWith("/scheduling/resource/"),
);
const isExceptionCenter = computed(
    () => route.path === "/scheduling/planning/exception-center",
);
const isPartStatusQuery = computed(
    () => route.path === "/part-status/query",
);
const showCopyright = computed(() => {
    const routeKeys = [
        route.path,
        route.fullPath,
        route.meta?.activeMenu,
        route.name,
    ];
    const isVisualScreen = routeKeys
        .filter(Boolean)
        .some(
            (item) =>
                String(item).includes("/visualScreen") ||
                item === "ProductionVisualScreen",
        );
    return route.name !== "ProductionDrive" && !isExceptionCenter.value && !isPartStatusQuery.value && !isVisualScreen;
});

watch(
    () => route.fullPath,
    () => {
        syncRouteState();
    },
    { immediate: true },
);

function syncRouteState() {
    if (route.name) {
        tagsViewStore.addView(route);
    }
    if (route.meta.link) {
        tagsViewStore.addIframeView(route);
    }
}
</script>

<style lang="scss" scoped>
.app-main {
    /* 50= navbar  50  */
    min-height: calc(100vh - 50px);
    width: 100%;
    position: relative;
    overflow: hidden;
}

.app-main.is-production-drive {
    min-height: calc(100dvh - 50px);
    height: calc(100dvh - 50px);
    padding-bottom: 0 !important;
    overflow: hidden;
    background: #fff;
}

.app-main.is-exception-center {
    min-height: calc(100dvh - 50px);
    height: calc(100dvh - 50px);
    padding: 0 !important;
    overflow: hidden !important;
    background: #fff;
}

.app-main.is-scheduling-module {
    padding: 16px;
    box-sizing: border-box;
    background: #f5f7fa;
}

.fixed-header + .app-main {
    overflow-y: auto;
    scrollbar-gutter: auto;
    height: calc(100vh - 50px);
    min-height: 0px;
}

.fixed-header + .app-main.is-production-drive {
    margin-top: 50px;
    min-height: calc(100dvh - 50px);
    height: calc(100dvh - 50px);
    padding-bottom: 0 !important;
    overflow: hidden;
    scrollbar-gutter: auto;
    background: #fff;
}

.fixed-header + .app-main.is-exception-center {
    margin-top: 50px;
    min-height: calc(100dvh - 50px);
    height: calc(100dvh - 50px);
    padding: 0 !important;
    overflow: hidden !important;
    scrollbar-gutter: auto;
    background: #fff;
}

.app-main:has(.copyright) {
    padding-bottom: 36px;
}

.fixed-header + .app-main {
    margin-top: 50px;
}

.hasTagsView {
    .app-main {
        /* 84 = navbar + tags-view = 50 + 34 */
        min-height: calc(100vh - 84px);
    }

    .app-main.is-production-drive {
        min-height: calc(100dvh - 84px);
        height: calc(100dvh - 84px);
    }

    .app-main.is-exception-center {
        min-height: calc(100dvh - 84px);
        height: calc(100dvh - 84px);
    }

    .fixed-header + .app-main {
        margin-top: 84px;
        height: calc(100vh - 84px);
        min-height: 0px;
    }

    .fixed-header + .app-main.is-production-drive {
        margin-top: 84px;
        min-height: calc(100dvh - 84px);
        height: calc(100dvh - 84px);
    }

    .fixed-header + .app-main.is-exception-center {
        margin-top: 84px;
        min-height: calc(100dvh - 84px);
        height: calc(100dvh - 84px);
    }
}

/* 移动端fixed-header优化 */
@media screen and (max-width: 991px) {
    .fixed-header + .app-main {
        padding-bottom: max(
            60px,
            calc(constant(safe-area-inset-bottom) + 40px)
        );
        padding-bottom: max(60px, calc(env(safe-area-inset-bottom) + 40px));
        overscroll-behavior-y: none;
    }

    .hasTagsView .fixed-header + .app-main {
        padding-bottom: max(
            60px,
            calc(constant(safe-area-inset-bottom) + 40px)
        );
        padding-bottom: max(60px, calc(env(safe-area-inset-bottom) + 40px));
        overscroll-behavior-y: none;
    }
}

@supports (-webkit-touch-callout: none) {
    @media screen and (max-width: 991px) {
        .fixed-header + .app-main {
            padding-bottom: max(
                17px,
                calc(constant(safe-area-inset-bottom) + 10px)
            );
            padding-bottom: max(17px, calc(env(safe-area-inset-bottom) + 10px));
            height: calc(100svh - 50px);
            height: calc(100dvh - 50px);
        }

        .hasTagsView .fixed-header + .app-main {
            padding-bottom: max(
                17px,
                calc(constant(safe-area-inset-bottom) + 10px)
            );
            padding-bottom: max(17px, calc(env(safe-area-inset-bottom) + 10px));
            height: calc(100svh - 84px);
            height: calc(100dvh - 84px);
        }
    }
}
</style>

<style lang="scss">
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}

::-webkit-scrollbar-track {
    background-color: #f1f1f1;
}

::-webkit-scrollbar-thumb {
    background-color: #c0c0c0;
    border-radius: 3px;
}
</style>
