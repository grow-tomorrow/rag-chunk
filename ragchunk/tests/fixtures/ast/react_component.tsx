import React from 'react';

export function UserProfile({ userId, name }: { userId: string; name: string }) {
  return (
    <div>
      <h1>{name}</h1>
      <p>User ID: {userId}</p>
    </div>
  );
}

export const ProductCard = ({ product }: { product: Product }) => {
  return <div>{product.name}</div>;
};

export default function HomePage() {
  return <div>Home</div>;
}

