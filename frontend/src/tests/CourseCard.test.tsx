import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import CourseCard from '../components/CourseCard'

describe('CourseCard', () => {
  const mockCourse = {
    id: 'CS-101',
    title: 'Intro to Programming',
    description: 'Learn to code.',
    credits: 4,
    sections: []
  }

  it('renders course information correctly', () => {
    render(<CourseCard course={mockCourse} onClick={() => {}} />)
    
    expect(screen.getByText('CS-101')).toBeInTheDocument()
    expect(screen.getByText('Intro to Programming')).toBeInTheDocument()
    expect(screen.getByText('4 Units')).toBeInTheDocument()
  })

  it('calls onClick when clicked', () => {
    const handleClick = vi.fn()
    render(<CourseCard course={mockCourse} onClick={handleClick} />)
    
    fireEvent.click(screen.getByText('Intro to Programming'))
    expect(handleClick).toHaveBeenCalledWith(mockCourse)
  })
})
