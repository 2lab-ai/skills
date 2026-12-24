import { z } from "zod";
import type { SceneType } from "./types";

// Every scene in types.ts; the compiler objects when one is added there and not here.
const SCENE_TYPES = {
  hero: 0,
  list: 0,
  grid: 0,
  code: 0,
  flow: 0,
  chat: 0,
  stat: 0,
  quote: 0,
  timeline: 0,
  comparison: 0,
  emoji: 0,
  image: 0,
  bigtext: 0,
  terminal: 0,
  tokenPredict: 0,
  matrixRain: 0,
  progressBar: 0,
  radar: 0,
  countdown: 0,
  map: 0,
  callout: 0,
  splitScreen: 0,
  typewriter: 0,
  pyramid: 0,
  reveal: 0,
  infographic: 0,
  trainingData: 0,
  systemPrompt: 0,
  conversation: 0,
  flowchart: 0,
} satisfies Record<SceneType, 0>;
const SceneTypeSchema = z.enum(Object.keys(SCENE_TYPES) as [SceneType, ...SceneType[]]);

const StyleSchema = z.object({
  background: z.string().optional(),
  accentColor: z.string().optional(),
  textColor: z.string().optional(),
}).optional();

const SceneConfigSchema = z.object({
  id: z.string().min(1),
  type: SceneTypeSchema,
  narration: z.string().min(1),
  durationInSeconds: z.number().positive().optional(),
  data: z.record(z.string(), z.unknown()),
  style: StyleSchema,
});

export const VideoConfigSchema = z.object({
  title: z.string().min(1),
  fps: z.number().int().positive().default(30),
  width: z.number().int().positive().default(1920),
  height: z.number().int().positive().default(1080),
  defaultStyle: z.object({
    background: z.string().default("#0f0f23"),
    accentColor: z.string().default("#00d4ff"),
    textColor: z.string().default("#ffffff"),
    fontFamily: z.string().default("'Pretendard', 'Noto Sans KR', sans-serif"),
  }),
  scenes: z.array(SceneConfigSchema).min(1),
});

export type VideoConfigInput = z.input<typeof VideoConfigSchema>;
export type VideoConfigOutput = z.output<typeof VideoConfigSchema>;
