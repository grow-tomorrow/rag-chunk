import { GetServerSideProps } from 'next';

export default function HomePage() {
  return <div>Home</div>;
}

export const getServerSideProps: GetServerSideProps = async () => {
  return { props: {} };
};

