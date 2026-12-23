// Public labels only. The owner’s unpublished picks and the bonus text stay in Functions.
export const TOPICS = {
  workshop: "Workshop", domology: "Domology", domecabin: "Dome Cabin",
  storybooks: "Storybooks", ai: "AI projects",
} as const;
export type Topic = keyof typeof TOPICS;

export const BONUSES = {
  prompt: "An AI project prompt",
  lesson: "A video lesson",
  chapter: "A book preview",
  sketch: "A Dome Sketch exercise",
  calculator: "A calculator challenge",
} as const;
export type Bonus = keyof typeof BONUSES;
export interface ClubPick {
  id: string;
  title: string;
  url: string;
  topic: Topic;
  bonus: Bonus;
}
export interface ClubPost extends ClubPick {
  note: string;
  published: boolean;
}
export interface ClubReward {
  note: string;
  to: string;
  label: string;
}
