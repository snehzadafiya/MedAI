export const topics = [
  {
    id: "sleep",
    title: "Sleep health",
    question: "How much sleep do adults need?",
    answer:
      "Adults aged 18 to 60 generally need at least seven hours of sleep each night. The recommended range is seven to nine hours for ages 61 to 64 and seven to eight hours for ages 65 and older.",
    page: 1,
    source: "About Sleep",
    path: "sleep/about",
  },
  {
    id: "hands",
    title: "Hand hygiene",
    question: "How should I wash my hands?",
    answer:
      "Wet your hands with clean running water and use soap. Scrub for at least 20 seconds, including the backs of your hands, between your fingers and under your nails. Rinse and dry with a clean towel or air dry.",
    page: 3,
    source: "About Handwashing",
    path: "clean-hands/about",
  },
  {
    id: "stroke",
    title: "Stroke awareness",
    question: "What are common signs of stroke?",
    answer:
      "Call local emergency services immediately if you suspect a stroke, even if the symptoms disappear. Warning signs can include sudden weakness on one side, changes in speech, trouble seeing or difficulty walking.",
    page: 4,
    source: "Signs and Symptoms of Stroke",
    path: "stroke/signs-symptoms",
  },
] as const;
