<!-- 湖北医药学院官方 VI 吉祥物 IP「湖小医」：男生版 / 女生版（素材源自 vi.hbmu.edu.cn A-7.1 / A-7.2） -->
<template>
  <img
    :src="src"
    :alt="alt"
    class="medical-mascot"
    :style="styleObj"
    draggable="false"
    loading="lazy"
  />
</template>

<script setup lang="ts">
import { computed } from "vue";
import mascotMale from "../../assets/ai/mascot_male.png";
import mascotFemale from "../../assets/ai/mascot_female.png";
import stickerMale from "../../assets/ai/sticker_male_happy.png";
import stickerFemale from "../../assets/ai/sticker_female_wink.png";

const props = withDefaults(
  defineProps<{
    /** 显示尺寸：full 为高度(px)，sticker 为边长(px) */
    size?: number;
    /** 男生版 / 女生版 */
    gender?: "male" | "female";
    /** full=全身像，sticker=圆形表情头像 */
    variant?: "full" | "sticker";
  }>(),
  { size: 96, gender: "male", variant: "full" }
);

const isSticker = computed(() => props.variant === "sticker");

const src = computed(() => {
  if (isSticker.value) {
    return props.gender === "female" ? stickerFemale : stickerMale;
  }
  return props.gender === "female" ? mascotFemale : mascotMale;
});

const alt = computed(
  () => `湖小医${props.gender === "female" ? "女生版" : "男生版"}吉祥物`
);

const styleObj = computed(() =>
  isSticker.value
    ? { width: `${props.size}px`, height: `${props.size}px` }
    : { height: `${props.size}px`, width: "auto" }
);
</script>

<style scoped>
.medical-mascot {
  display: block;
  user-select: none;
  -webkit-user-drag: none;
  object-fit: contain;
}
</style>
