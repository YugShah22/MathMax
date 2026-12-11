import './globals.css';

export const metadata = {
  title: 'MathMax',
  description: 'AI-powered math paper evaluation for teachers and students.',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
