import { useState, useEffect } from 'react';

export function useDiscounts(userId: string) {
  const [discounts, setDiscounts] = useState([]);
  
  useEffect(() => {
    fetchDiscounts(userId).then(setDiscounts);
  }, [userId]);
  
  return discounts;
}

export const useProducts = () => {
  const [products, setProducts] = useState([]);
  return products;
};

