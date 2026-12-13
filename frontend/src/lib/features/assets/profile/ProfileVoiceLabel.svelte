<!--
  ProfileVoiceLabel — a voice of the asset profile named with its icon before its label (87 B1, D-17), on one line that
  cuts when it must: a table cell, an option of the selector, a window's title.
-->
<script lang="ts">
    import ProfileVoiceIcon from './ProfileVoiceIcon.svelte';

    interface Props {
        voiceKey: string;
        label: string;
        size?: number;
        class?: string;
    }

    let {voiceKey, label, size = 14, class: className = ''}: Props = $props();
</script>

<span class="inline-flex min-w-0 max-w-full items-center gap-1.5 {className}">
    <ProfileVoiceIcon {voiceKey} {size} class="text-lf-muted" />
    <span class="min-w-0 truncate">{label}</span>
</span>
