import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const post = z.object({
  title: z.string(),
  description: z.string(),
  date: z.coerce.date(),
  category: z.string(),
  cover: z.string(),
  related: z.array(z.string()).default([]),
  categories: z.array(z.string()).default([]),
});

export const collections = {
  articles: defineCollection({ loader: glob({ pattern: '*.md', base: './src/content/articles' }), schema: post }),
  blog: defineCollection({ loader: glob({ pattern: '*.md', base: './src/content/blog' }), schema: post }),
};
