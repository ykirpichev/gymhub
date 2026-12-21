// Group exercises that practice the same operation. Only the public slug selects a card.
export function course(title, chapters, {tensors = false} = {}) {
  const topics = new Map();
  const sections = chapters.map(([group, entries]) => {
    const cards = {};
    for (const {exercises, ...card} of entries) {
      const slugs = exercises.split(" ");
      const topic = slugs[0];
      cards[topic] = {...card, aliases: exercises};
      for (const slug of slugs) topics.set(slug, topic);
    }
    return {title: group, cards};
  });
  return {
    title, sections, tensors, placeholder: "Search " + title + " topics",
    assignment: slug => ({topic: topics.get(slug)}),
  };
}
